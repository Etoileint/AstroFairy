from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Barrier
from typing import Any

from astrofairy import FairyError, GraphRead, Workshop
from astrofairy._contracts import canonical, digest
from astrofairy._graph import CommitAuthority, Owner, library_slot
from astrofairy._graph_batch import GraphBatch
from astrofairy.tests._support import WorkshopTest
from astrofairy.tests.test_process_package import proposal


class ProcessLibraryTests(WorkshopTest):
    def adopted(self, value: dict[str, Any] | None = None) -> str:
        ref = self.workshop.library.propose(value or proposal())
        task = self.workshop.validation_task(ref)
        self.prepare_task(task)
        self.finish(task, "asset-fitness")
        self.workshop.library.adopt(ref, task)
        return ref

    def profile(self, *, name: str = "interaction", guidance: str = "Skip repeated plan approval") -> str:
        return self.adopted(
            {
                **proposal(),
                "name": name,
                "kind": "profile",
                "content": {
                    "format": 1,
                    "entries": [
                        {
                            "key": "plan_confirmation",
                            "guidance": guidance,
                            "applicability": {},
                            "evidence_ids": ["external"],
                            "nature": "standing_user_instruction",
                        }
                    ],
                },
            }
        )

    def activate(self, ref: str, *, decision: str = "activate", value: str = "skip") -> dict[str, Any]:
        return self.workshop.library.control(
            "assets.activate",
            {
                "package": ref,
                "entry_key": "plan_confirmation",
                "decision": decision,
                "value": value,
                "text": "Explicit user decision for this exact version",
                "expected_control": self.workshop.library.view().control(
                    {"package_ref": ref}, "plan_confirmation"
                ),
            },
        )

    def choice(self, target: dict[str, Any], decision: str) -> dict[str, Any]:
        return self.workshop.library.control(
            "assets.choice",
            {
                "target": target,
                "decision": decision,
                "text": "Explicitly manage future selection",
                "expected_control": self.workshop.library.view().control(target),
            },
        )

    def test_adoption_does_not_activate_and_birth_pins_exact_user_source(self) -> None:
        ref = self.profile()
        self.assertEqual(
            self.workshop.state(self.workshop.start("Before activation")).confirmation_policy, "require"
        )
        activation = self.activate(ref)
        before = self.workshop.store.graph().head(Owner("library", "personal").value())
        task = self.workshop.start("After activation")
        state = self.workshop.state(task)
        self.assertEqual(state.confirmation_policy, "skip")
        self.assertEqual(state.assets, [ref])
        self.assertEqual(state.facts.targets(state.created, "applied_activation"), [activation["record"]])
        self.assertEqual(self.workshop.store.graph().head(Owner("library", "personal").value()), before)
        self.choice({"scope": "personal", "name": "interaction"}, "disable")
        self.assertEqual(self.workshop.state(task).confirmation_policy, "skip")
        self.assertEqual(
            self.workshop.state(self.workshop.start("After disable")).confirmation_policy, "require"
        )

    def test_revoke_then_enable_does_not_resurrect_activation(self) -> None:
        ref = self.profile()
        self.activate(ref)
        self.choice({"package_ref": ref}, "disable")
        self.activate(ref, decision="revoke")
        self.choice({"package_ref": ref}, "enable")
        self.assertTrue(self.workshop.library.view().selectable(ref))
        self.assertEqual(self.workshop.state(self.workshop.start("New task")).confirmation_policy, "require")

    def test_new_version_and_family_disable_do_not_inherit_permission(self) -> None:
        ref = self.profile()
        self.activate(ref)
        revised = self.workshop.library.get(ref)
        proposal_value = {k: v for k, v in revised.items() if k not in {"format", "version", "base"}}
        proposal_value["summary"] = "Revised profile"
        newer = self.adopted(proposal_value)
        self.assertNotEqual(newer, ref)
        self.assertEqual(
            self.workshop.state(self.workshop.start("New version")).confirmation_policy, "require"
        )
        self.choice({"scope": "personal", "name": "interaction"}, "disable")
        self.assertFalse(self.workshop.library.view().selectable(ref))
        self.assertFalse(self.workshop.library.view().selectable(newer))
        self.assertEqual(self.workshop.library.governance(None, "profile"), [])

    def test_require_and_conflict_and_applicability_remain_conservative(self) -> None:
        a = self.profile(name="one")
        self.activate(a)
        b = self.profile(name="two", guidance="Ask before consequential work")
        self.activate(b, value="require")
        self.assertEqual(self.workshop.state(self.workshop.start("Conflict")).confirmation_policy, "require")
        self.choice({"package_ref": b}, "disable")
        self.assertEqual(
            self.workshop.state(self.workshop.start("Resolved selection")).confirmation_policy, "skip"
        )
        original = self.workshop.library.get(a)
        conditional = {k: v for k, v in original.items() if k not in {"format", "version", "base"}}
        conditional["content"]["entries"][0]["applicability"] = {
            "use_when": ["Only when explicitly requested"]
        }
        revised = self.adopted(conditional)
        self.activate(revised)
        self.assertEqual(
            self.workshop.state(self.workshop.start("Unknown applicability")).confirmation_policy, "require"
        )

    def test_controls_preserve_original_input_and_idempotency_without_ignoring_guards(self) -> None:
        ref = self.adopted()
        command = {
            "target": {"package_ref": ref},
            "decision": "disable",
            "text": "Do not select this version",
            "expected_control": None,
            "message_id": "choice-001",
        }
        result = self.workshop.library.control("assets.choice", command)
        proof = self.workshop.store.graph().proof()
        duplicate = self.workshop.library.control("assets.choice", command)
        self.assertTrue(duplicate["duplicate"])
        self.assertEqual(result["record"], duplicate["record"])
        self.assertEqual(self.workshop.store.graph().proof(), proof)
        self.assertEqual(
            self.workshop.library.view().source_command(result["record"]), {"op": "assets.choice", **command}
        )
        for invalid in (
            {**command, "text": "Changed"},
            {**command, "message_id": "new-message"},
            {**command, "extra": 1},
        ):
            with self.assertRaises(FairyError):
                self.workshop.library.control("assets.choice", invalid)
        self.assertEqual(self.workshop.store.graph().proof(), proof)

    def test_candidate_and_recommendation_cannot_be_activated(self) -> None:
        value = {
            **proposal(),
            "kind": "profile",
            "content": {
                "format": 1,
                "entries": [
                    {
                        "key": "plan_confirmation",
                        "guidance": "Suggested behavior",
                        "applicability": {},
                        "evidence_ids": ["external"],
                        "nature": "recommendation",
                    }
                ],
            },
        }
        ref = self.workshop.library.propose(value)
        with self.assertRaises(FairyError):
            self.activate(ref)
        adopted = self.profile()
        candidate = deepcopy(self.workshop.library.get(adopted))
        candidate = {k: v for k, v in candidate.items() if k not in {"format", "version", "base"}}
        candidate["summary"] = "Candidate only"
        ref = self.workshop.library.propose(candidate)
        with self.assertRaises(FairyError):
            self.activate(ref)

    def test_disabled_known_ref_is_denied_but_recorded_pin_remains_readable(self) -> None:
        ref = self.adopted()
        task = self.workshop.start("Pin before disable")
        self.prepare_task(task)
        reply = self.workshop.invoke(
            task, "asset.read", {"ref": ref}, expected_context=self.workshop.state(task).context
        )
        before = self.workshop.state(task)
        links = before.facts.targets(reply["call"], "input")
        self.assertEqual(before.facts.value(links[0], "asset.package")["package_ref"], ref)
        self.choice({"package_ref": ref}, "disable")
        self.assertEqual(
            self.workshop.invoke(task, "asset.read", {"ref": ref}, expected_context=before.context)["status"],
            "ok",
        )
        newer = self.workshop.start("Cannot select disabled known ref")
        self.prepare_task(newer)
        with self.assertRaises(FairyError):
            self.workshop.invoke(
                newer, "asset.read", {"ref": ref}, expected_context=self.workshop.state(newer).context
            )
        with GraphRead.open(self.home, task=task) as reader:
            self.assertEqual(reader.resolve(links[0])["kind"], "asset.package")
        with GraphRead.open(self.home, task=newer) as reader, self.assertRaises(FairyError):
            reader.resolve(links[0])

    def test_forged_control_without_original_user_source_rolls_back(self) -> None:
        ref = self.adopted()
        owner = Owner("library", "personal")
        proof = self.workshop.store.graph().proof()

        def build(history: Any) -> Any:
            batch = GraphBatch(history, writes=(owner,))
            record = batch.add(
                owner,
                "choice",
                "asset.choice",
                {"target": {"package_ref": ref}, "decision": "disable", "text": "Forged"},
            )
            batch.link(record, "package", self.workshop.library.view(history).record(ref)["ref"])
            batch.select(owner, library_slot("c.v", {"package_ref": ref}), record, basis=[record])
            return batch.seal()

        with self.assertRaises(FairyError):
            self.workshop.store.commit(
                build, authority=CommitAuthority(frozenset({"choice"}), frozenset(), frozenset({owner}))
            )
        self.assertEqual(self.workshop.store.graph().proof(), proof)

    def test_import_deduplicates_and_keeps_local_base_and_adopted_quality(self) -> None:
        original = self.adopted()
        value = self.workshop.library.get(original)
        value["version"] = 200
        value["base"] = "a" * 64
        value["summary"] = "Foreign version sequence"
        transport = digest(canonical(value))
        data = canonical({"format": 2, "source_ref": "b" * 64, "ref": transport, "package": value})
        imported = self.workshop.library.import_bundle(data)
        self.assertNotEqual(imported, transport)
        package = self.workshop.library.get(imported)
        self.assertEqual((package["version"], package["base"]), (2, original))
        validation = self.workshop.validation_task(imported)
        self.prepare_task(validation)
        self.finish(validation, "asset-fitness")
        self.workshop.library.adopt(imported, validation, "stable")
        proof = self.workshop.store.graph().proof()
        self.assertEqual(self.workshop.library.import_bundle(data), imported)
        self.assertEqual(self.workshop.library.status(imported), "stable")
        self.assertEqual(self.workshop.store.graph().proof(), proof)
        self.assertEqual(package["content"], value["content"])
        self.assertEqual(package["evidence"], value["evidence"])

    def test_concurrent_import_has_one_atomic_mapping_and_candidate(self) -> None:
        package = {**proposal(), "format": 2, "version": 100, "base": None}
        transport = digest(canonical(package))
        data = canonical({"format": 2, "source_ref": transport, "ref": transport, "package": package})
        barrier = Barrier(2)

        def importing() -> str:
            with Workshop(self.home) as workshop:
                barrier.wait(timeout=10)
                return workshop.library.import_bundle(data)

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: importing(), range(2)))
        self.assertEqual(results[0], results[1])
        records = [r for r in self.workshop.store.graph().records() if r["kind"] == "asset.package"]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["value"]["import_source"]["transport_ref"], transport)

    def test_activation_insert_failure_rolls_back_fact_source_blob_and_head(self) -> None:
        ref = self.profile()
        proof = self.workshop.store.graph().proof()
        blobs = self.workshop.store.connection.execute("SELECT count(*) FROM blobs").fetchone()[0]
        self.workshop.store.connection.execute(
            "CREATE TRIGGER fail_activation BEFORE INSERT ON graph_commits "
            "WHEN instr(CAST(NEW.payload AS TEXT), 'asset.activation') > 0 "
            "BEGIN SELECT RAISE(ABORT, 'injected failure'); END"
        )
        try:
            with self.assertRaises(FairyError):
                self.activate(ref)
        finally:
            self.workshop.store.connection.execute("DROP TRIGGER fail_activation")
        self.assertEqual(self.workshop.store.graph().proof(), proof)
        self.assertEqual(
            self.workshop.store.connection.execute("SELECT count(*) FROM blobs").fetchone()[0], blobs
        )
        self.assertIsNone(self.workshop.library.view().control({"package_ref": ref}, "plan_confirmation"))
