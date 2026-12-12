from __future__ import annotations

from copy import deepcopy
from typing import Any

from astrofairy._contracts import canonical, digest
from astrofairy._errors import FairyError
from astrofairy._graph import CommitAuthority, Owner, RecordRef, library_slot
from astrofairy._graph_batch import GraphBatch
from astrofairy._package_codec import bundle_value, package_value
from astrofairy.tests._support import WorkshopTest


def proposal() -> dict[str, Any]:
    return {
        "name": "source-guide",
        "scope": "personal",
        "kind": "guide",
        "summary": "Keep source evidence distinct",
        "tags": ["evidence"],
        "content": "Compare exact recorded facts before making a claim.",
        "evidence": [
            {
                "id": "external",
                "type": "external",
                "source": "User-supplied example",
                "note": "An external claim, not local verification",
            }
        ],
    }


class ProcessPackageTests(WorkshopTest):
    def test_proposal_is_canonical_graph_candidate_with_no_legacy_fact_tables(self) -> None:
        ref = self.workshop.library.propose(proposal())
        package = self.workshop.library.get(ref)
        self.assertEqual((package["format"], package["version"], package["base"]), (2, 1, None))
        self.assertEqual(self.workshop.store.get(ref), canonical(package))
        self.assertEqual(self.workshop.library.status(ref), "candidate")
        self.assertIsNone(self.workshop.library.head("personal", "source-guide"))
        tables = {
            row[0]
            for row in self.workshop.store.connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        self.assertTrue({"assets", "asset_events", "events"}.isdisjoint(tables))
        before = self.workshop.store.graph().proof()
        with self.assertRaises(FairyError):
            self.workshop.library.adopt(ref, "0" * 32)
        self.assertEqual(self.workshop.store.graph().proof(), before)

    def test_local_evidence_links_exact_records_without_advancing_the_source(self) -> None:
        task = self.workshop.start("A fixed local source")
        view = self.workshop.state(task)
        value = proposal()
        value["evidence"] += [
            {
                "id": "local",
                "type": "local",
                "records": [view.created, view.created],
                "note": "Exact birth evidence",
            }
        ]
        ref = self.workshop.library.propose(value)
        package = self.workshop.library.get(ref)
        self.assertEqual(package["evidence"][1]["records"], [view.created])
        self.assertEqual(self.workshop.state(task).seq, view.seq)
        history = self.workshop.store.graph()
        occurrence = self.workshop.library.view(history).record(ref)
        links = [
            r["target"]
            for r in history.relations(anchor=occurrence["ref"])
            if r["kind"] == "asset.package.cites"
        ]
        self.assertEqual(links, [view.created])
        body = history.commits()[occurrence["ref"]["commit"]].value()
        self.assertEqual([f["owner"] for f in body["footprints"]], [{"type": "library", "scope": "personal"}])

    def test_package_scope_byte_and_typed_evidence_mismatches_rollback(self) -> None:
        task = self.workshop.start("Provenance")
        created = self.workshop.state(task).created
        package = {**proposal(), "format": 2, "version": 1, "base": None}
        package["evidence"] += [
            {"id": "local", "type": "local", "records": [created], "note": "Pinned record"}
        ]
        owner = Owner("library", "personal")
        for attack in ("missing-citation", "wrong-scope", "noncanonical"):
            with self.subTest(attack=attack):
                before = self.workshop.store.graph().proof()

                def build(history: Any, case: str = attack) -> Any:
                    value = deepcopy(package)
                    if case == "wrong-scope":
                        value["scope"] = "team"
                    raw = canonical(value)
                    if case == "noncanonical":
                        raw = raw.replace(b":", b": ")
                    ref = self.workshop.store.put(raw)
                    batch = GraphBatch(history, writes=(owner,))
                    content = batch.add(owner, "content", "content", {"ref": ref, "bytes": len(raw)})
                    record = batch.add(
                        owner, "package", "asset.package", {"package_ref": ref, "origin": "proposed"}
                    )
                    batch.link(record, "package_content", content)
                    if case != "missing-citation":
                        batch.link(record, "cites", created)
                    quality = batch.add(owner, "quality", "asset.quality", {"status": "candidate"})
                    batch.link(quality, "package", record)
                    batch.select(owner, library_slot("q", {"package_ref": ref}), quality, basis=[record])
                    return batch.seal()

                with self.assertRaises(FairyError) as caught:
                    self.workshop.store.commit(
                        build,
                        authority=CommitAuthority(
                            frozenset({"package"}),
                            frozenset(),
                            frozenset({owner}),
                            frozenset({RecordRef.parse(created)}),
                        ),
                    )
                self.assertEqual(caught.exception.code, "integrity_failure")
                self.assertEqual(self.workshop.store.graph().proof(), before)

    def test_closed_typed_evidence_and_profile_schema_reject_invalid_claims(self) -> None:
        profile = {
            **proposal(),
            "kind": "profile",
            "content": {
                "format": 1,
                "entries": [
                    {
                        "key": "cite",
                        "guidance": "Cite source facts",
                        "applicability": {},
                        "evidence_ids": ["external"],
                        "nature": "recommendation",
                    }
                ],
            },
        }
        ref = self.workshop.library.propose(profile)
        self.assertEqual(self.workshop.library.get(ref)["content"], profile["content"])
        self.assertFalse(any(r["kind"] == "asset.activation" for r in self.workshop.store.graph().records()))
        variants = []
        for field, value in (("evidence_ids", ["missing"]), ("nature", []), ("key", "BAD")):
            invalid = deepcopy(profile)
            invalid["content"]["entries"][0][field] = value
            variants.append(invalid)
        variants += [
            {**proposal(), "kind": []},
            {**proposal(), "scope": False},
            {**proposal(), "format": 1},
            {
                **proposal(),
                "evidence": [
                    {"id": "x", "type": "external", "source": "Claim", "note": "Text", "records": []}
                ],
            },
        ]
        before = self.workshop.store.graph().proof()
        for value in variants:
            with self.subTest(value=value), self.assertRaises(FairyError):
                self.workshop.library.propose(value)
            self.assertEqual(self.workshop.store.graph().proof(), before)

    def test_transport_is_external_claim_and_does_not_create_local_proof(self) -> None:
        ref = self.workshop.library.propose(proposal())
        package = self.workshop.library.get(ref)
        package["evidence"][0]["source"] = canonical(
            {"store": "0" * 32, "commit": "1" * 64, "key": "private"}
        ).decode()
        transported = digest(canonical(package))
        bundle = {"format": 2, "source_ref": ref, "ref": transported, "package": package}
        self.assertEqual(bundle_value(bundle), bundle)
        self.assertNotEqual(transported, ref)
        with self.assertRaises(FairyError):
            bundle_value({**bundle, "ref": ref})
        with self.assertRaises(FairyError):
            package_value({**package, "format": 1})

    def test_same_canonical_package_keeps_value_identity_across_occurrences(self) -> None:
        ref = self.workshop.library.propose(proposal())
        before = self.workshop.library.view().record(ref)["ref"]
        raw = self.workshop.store.get(ref)
        owner = Owner("library", "personal")

        def build(history: Any) -> Any:
            batch = GraphBatch(history, writes=(owner,))
            content = batch.add(owner, "repeated-content", "content", {"ref": ref, "bytes": len(raw)})
            record = batch.add(
                owner, "repeated-package", "asset.package", {"package_ref": ref, "origin": "proposed"}
            )
            batch.link(record, "package_content", content)
            quality = batch.add(owner, "repeated-quality", "asset.quality", {"status": "candidate"})
            batch.link(quality, "package", record)
            batch.select(owner, library_slot("q", {"package_ref": ref}), quality, basis=[record])
            return batch.seal()

        self.workshop.store.commit(
            build, authority=CommitAuthority(frozenset({"package"}), frozenset(), frozenset({owner}))
        )
        self.assertNotEqual(self.workshop.library.view().record(ref)["ref"], before)
        self.assertEqual(self.workshop.store.get(ref), raw)
        self.assertEqual(digest(canonical(self.workshop.library.get(ref))), ref)
