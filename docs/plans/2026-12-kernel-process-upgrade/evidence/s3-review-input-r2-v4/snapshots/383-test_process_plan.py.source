from __future__ import annotations

from copy import deepcopy

from astrofairy._errors import FairyError
from astrofairy._graph import GraphRead
from astrofairy.tests._process_task_support import ProcessTaskCase


class ProcessPlanTests(ProcessTaskCase):
    def test_empty_library_requires_an_explicit_plan_and_confirmation(self) -> None:
        view = self.view()
        self.assertEqual(view.confirmation_policy, "require")
        self.assertIsNone(view.plan)
        self.plan()
        self.assertFalse(self.view().work_ready())
        self.send(self.decision(message="initial-accept"))
        self.assertTrue(self.view().work_ready())

    def test_patch_changes_only_b_and_reuses_a_c_with_plan_local_and_edges(self) -> None:
        self.plan()
        previous = self.view()
        old = {item["key"]: item["ref"] for item in previous.plan["intents"]}
        self.send(self.decision(message="old-accept"))
        self.send(
            {
                "op": "plan.patch",
                "expected_agreement": previous.agreement,
                "base_plan": previous.plan["ref"],
                "reason": "Correct only b",
                "upsert": [{"key": "b", "intention": "Inspect the corrected source", "revises": old["b"]}],
            }
        )
        current = self.view()
        new = {item["key"]: item["ref"] for item in current.plan["intents"]}
        self.assertEqual(new["a"], old["a"])
        self.assertEqual(new["c"], old["c"])
        self.assertNotEqual(new["b"], old["b"])
        self.assertCountEqual(current.plan["dependencies"], previous.plan["dependencies"])
        self.assertFalse(current.work_ready())
        self.assertEqual(previous.plan["order"], ["a", "b", "c"])

    def test_dependency_cycle_is_rejected_without_advancing_the_task(self) -> None:
        self.plan()
        view = self.view()
        with self.assertRaises(FairyError):
            self.send(
                {
                    "op": "plan.patch",
                    "expected_agreement": view.agreement,
                    "base_plan": view.plan["ref"],
                    "reason": "Cycle must fail",
                    "dependencies": [{"after": "a", "before": "b"}, {"after": "b", "before": "a"}],
                }
            )
        self.assertEqual(self.view().seq, view.seq)

    def test_omitted_dependencies_drop_removed_incident_edges(self) -> None:
        self.plan()
        view = self.view()
        self.send(
            {
                "op": "plan.patch",
                "expected_agreement": view.agreement,
                "base_plan": view.plan["ref"],
                "reason": "Remove b",
                "remove": ["b"],
            }
        )
        self.assertEqual(self.view().plan["order"], ["a", "c"])
        self.assertEqual(self.view().plan["dependencies"], [{"after": "c", "before": "a"}])

    def test_same_key_does_not_implicitly_replace_an_intent(self) -> None:
        self.plan()
        view = self.view()
        with self.assertRaises(FairyError):
            self.send(
                {
                    "op": "plan.patch",
                    "expected_agreement": view.agreement,
                    "base_plan": view.plan["ref"],
                    "reason": "No silent remapping",
                    "upsert": [{"key": "b", "intention": "A different intention"}],
                }
            )

    def test_pure_reader_and_command_view_agree_at_the_same_cut(self) -> None:
        self.plan()
        with GraphRead.open(self.home, task=self.task) as reader:
            actual = reader.task_view()
            self.assertEqual(actual.plan, self.view().plan)
            actual.plan["order"].reverse()
            self.assertEqual(reader.task_view().plan, self.view().plan)
            invalid = deepcopy(self.view().agreement)
            invalid["key"] = "not-the-agreement"
            with self.assertRaises(FairyError):
                self.send(
                    {
                        "op": "plan.patch",
                        "expected_agreement": invalid,
                        "base_plan": self.view().plan["ref"],
                        "reason": "Ref must match",
                    }
                )

    def test_explicit_replacement_mapping_preserves_topology_when_a_key_changes(self) -> None:
        self.plan()
        view = self.view()
        original = next(item["ref"] for item in view.plan["intents"] if item["key"] == "b")
        self.send(
            {
                "op": "plan.patch",
                "expected_agreement": view.agreement,
                "base_plan": view.plan["ref"],
                "reason": "Rename the explicitly revised intention",
                "upsert": [{"key": "replacement", "intention": "A corrected source", "revises": original}],
            }
        )
        current = self.view()
        self.assertEqual(current.plan["order"], ["a", "replacement", "c"])
        self.assertCountEqual(
            current.plan["dependencies"],
            [{"after": "c", "before": "a"}, {"after": "c", "before": "replacement"}],
        )

    def test_maximum_plan_members_and_dependencies_are_supported_together(self) -> None:
        view = self.view()
        keys = ["step-" + str(index) for index in range(256)]
        edges = [
            {"after": keys[after], "before": keys[before]}
            for after in range(1, 256)
            for before in range(after)
        ][:4096]
        result = self.send(
            {
                "op": "plan",
                "expected_agreement": view.agreement,
                "base_plan": None,
                "reason": "Exercise the declared combined boundary",
                "intents": [{"key": key, "intention": "Inspect " + key} for key in keys],
                "order": keys,
                "dependencies": edges,
            }
        )
        actual = self.view()
        self.assertEqual(len(actual.plan["intents"]), 256)
        self.assertEqual(len(actual.plan["dependencies"]), 4096)
        self.assertEqual(actual.plan["ref"], result["record"])
        with GraphRead.open(self.home, task=self.task) as reader:
            self.assertEqual(reader.task_view().plan, actual.plan)
        self.send(self.decision(message="maximum-plan-confirmed"))
        with GraphRead.open(self.home, task=self.task) as reader:
            confirmed = reader.task_view()
        self.assertTrue(confirmed.work_ready())
        self.assertEqual(confirmed.plan, actual.plan)
