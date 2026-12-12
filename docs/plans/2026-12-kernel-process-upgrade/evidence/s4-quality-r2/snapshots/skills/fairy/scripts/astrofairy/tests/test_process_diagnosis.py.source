from __future__ import annotations

from astrofairy._capabilities import Capability
from astrofairy._contracts import canonical
from astrofairy._graph import GraphRead
from astrofairy.tests._support import WorkshopTest


class ProcessDiagnosisTests(WorkshopTest):
    def test_text_and_graph_share_exact_fixed_cut_problem_basis_without_writes(self) -> None:
        task = self.workshop.start("Locate missing declarations")
        state = self.workshop.state(task)
        proof = self.workshop.store.graph().proof()
        with GraphRead.open(self.home, task=task) as reader:
            fixed = reader.task_view()
            checks = fixed.mechanical_issues()
            frame = reader.query({"kind": "issues", "node_limit": 200, "relation_limit": 400}, cut=fixed.cut)
        self.assertEqual(canonical(checks), canonical(state.mechanical_issues()))
        nodes = {canonical(node["ref"]): node for node in frame["nodes"]}
        for check in checks:
            for ref in check["targets"]:
                self.assertIn(
                    {"code": check["code"], "basis": check["basis"]}, nodes[canonical(ref)]["indications"]
                )
        self.assertIn("plan_missing", {check["code"] for check in checks})
        self.assertEqual(self.workshop.store.graph().proof(), proof)

    def test_ordinary_model_diagnosis_does_not_resolve_a_failed_review(self) -> None:
        task = self.workshop.start("Diagnose a recorded failure")
        self.produce(task)
        self.semantic(task, verdict="fail")
        before = self.workshop.state(task)
        failure = before.unresolved_failures()[0]["id"]
        begun = self.workshop.submit(
            task,
            {
                "op": "request",
                "purpose": "Investigate this failure",
                "responds_to": [failure],
                "expected_context": before.context,
            },
        )
        self.workshop.submit(
            task,
            {
                "op": "report",
                "call": begun["call"],
                "text": "A possible cause; this report does not prove a repair",
            },
        )
        after = self.workshop.state(task)
        self.assertIn(failure, [row["id"] for row in after.unresolved_failures()])
        with GraphRead.open(self.home, task=task) as reader:
            frame = reader.query({"kind": "issues", "node_limit": 200, "relation_limit": 400})
        node = next(row for row in frame["nodes"] if row["ref"] == failure)
        self.assertIn("failed_check", {row["code"] for row in node["indications"]})
        self.assertTrue(any(row["kind"] == "call.responds_to" for row in frame["relations"]))
        self.assertFalse(after.complete())

    def test_live_checker_change_does_not_rewrite_historical_issue_frame(self) -> None:
        task = self.workshop.start("Keep historical diagnosis stable")
        self.produce(task)
        self.finish(task)
        with GraphRead.open(self.home, task=task) as reader:
            before = reader.query({"kind": "issues"})
            shared = self.workshop.capabilities["snapshot.check"]
            self.workshop.register(
                "snapshot.check",
                Capability(
                    shared.effect,
                    shared.handler,
                    admission=shared.admission,
                    description="Different current checker",
                    input_schema=shared.input_schema,
                ),
                replace=True,
            )
            after = reader.query({"kind": "issues"}, cut=before["cut"])
        self.assertEqual(canonical(before), canonical(after))
        self.assertFalse(self.workshop.state(task).complete())
        self.assertEqual(self.workshop.state(task).mechanical_issues(), [])

    def test_issue_cursor_keeps_its_original_cut_after_source_append(self) -> None:
        task = self.workshop.start("Paginate a fixed diagnosis")
        with GraphRead.open(self.home, task=task) as reader:
            query = {"kind": "issues", "node_limit": 1, "relation_limit": 1}
            page = reader.query(query)
            cut = page["cut"]
            refs = [node["ref"] for node in page["nodes"]]
            late = self.workshop.submit(task, {"op": "feedback", "text": "A newer source fact"})["record"]
            while page["coverage"]["next_cursor"] is not None:
                page = reader.query(query, cursor=page["coverage"]["next_cursor"])
                self.assertEqual(page["cut"], cut)
                refs.extend(node["ref"] for node in page["nodes"])
        self.assertNotIn(late, refs)
        self.assertEqual(len(refs), len({canonical(ref) for ref in refs}))
