from __future__ import annotations

import copy
import sqlite3
import tempfile
import unittest
import uuid
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import Mock, patch

from astrofairy import FairyError, GraphRead, Workshop, _maintenance
from astrofairy._contracts import canonical, digest, parse_json
from astrofairy._documents import audit_document, freeze
from astrofairy._graph import Commit, CommitAuthority, GraphHistory, Owner, parse_commit
from astrofairy._limits import LIMITS
from astrofairy._maintenance import audit_state, backup_state, restore_state, verify_backup
from astrofairy._store import Store
from astrofairy.tests._process_support import captured_pair, change, record, relation, save, start


class MaintenanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.home = self.root / "home"
        self.store = Store(self.home)
        self.addCleanup(self.store.close)
        self.owner = Owner("task", uuid.uuid4().hex)
        self.created = start(self.store, self.owner)

    def backup(self, name: str = "backup") -> Path:
        target = self.root / name
        backup_state(self.home, target)
        return target

    def symlink(self, path: Path, target: Path) -> None:
        try:
            path.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("This host cannot create the required synthetic symlink")

    def content(self, data: bytes = b"captured value") -> tuple[str, dict[str, Any]]:
        ref = self.store.put(data)
        member = {
            "path": "part.txt",
            "ref": ref,
            "bytes": len(data),
            "media_type": "text/plain",
            "role": "main",
        }
        return ref, member

    def progress(self, member: dict[str, Any]) -> dict[str, Any]:
        records = [
            record(
                self.owner,
                "delivery",
                "delivery.plan",
                {
                    "format": 1,
                    "members": {
                        "format": 1,
                        "members": [{key: member[key] for key in ("path", "role", "media_type")}],
                    },
                },
            ),
            record(self.owner, "progress", "delivery.progress", {"status": "done", "member": member}),
        ]
        links = [relation("progress-plan", "delivery.progress.plan", "progress", {"local": "delivery"})]
        heads = [
            {
                "owner": self.owner.value(),
                "slot": "task.delivery_plan",
                "expected": None,
                "next": {"local": "delivery"},
                "basis": [self.created.reference("agreement").value()],
            }
        ]
        return change(self.store, (self.owner,), records, links, heads)

    def test_learning_decisions_and_partial_delivery_restore_with_typed_links(self) -> None:
        pair = captured_pair(self.store)
        _ref, member = self.content()
        progress = save(self.store, self.progress(member), writers=("prepare-delivery",), write=(self.owner,))
        before = self.store.graph()
        backup = self.backup()
        destination = self.root / "recovered"
        restore_state(backup, destination)
        restored = Store.read_only(destination)
        try:
            after = restored.graph()
            self.assertEqual(before.sealed(), after.sealed())
            self.assertEqual(before.records(), after.records())
            self.assertEqual(before.relations(), after.relations())
            self.assertEqual(after.record(progress.reference("progress").value())["value"]["member"], member)
            self.assertEqual(
                after.record(pair["shared"].reference("decision").value())["value"]["decision"], "maintain"
            )
            self.assertTrue((destination / "workspaces" / pair["child"].key).is_dir())
        finally:
            restored.close()
        self.assertEqual(
            audit_document(destination, pair["document"]["document"], task=pair["source"].key)["seq"], 2
        )

    def test_unknown_event_kind_and_uncaptured_progress_ref_are_rejected(self) -> None:
        unknown = change(
            self.store, (self.owner,), [record(self.owner, "unknown", "unknown_future_event", {})]
        )
        with self.assertRaises(FairyError):
            save(self.store, unknown, writers=("prepare-delivery",), write=(self.owner,))
        bad = {"ref": "0" * 64, "path": "part.txt", "bytes": 1, "media_type": "text/plain", "role": "main"}
        with self.assertRaises(FairyError):
            save(self.store, self.progress(bad), writers=("prepare-delivery",), write=(self.owner,))
        self.assertEqual(len(self.store.graph().sealed()), 1)

    def test_absent_archive_is_allowed(self) -> None:
        self.assertEqual(audit_state(self.home)["documents"], 0)
        backup = self.backup()
        self.assertFalse((backup / "documents.sqlite3").exists())
        self.assertTrue(verify_backup(backup)["verified"])

    def test_dangling_archive_is_not_omitted(self) -> None:
        self.symlink(self.home / "documents.sqlite3", self.root / "missing")
        with self.assertRaises(FairyError):
            audit_state(self.home)
        target = self.root / "invalid-archive"
        with self.assertRaises(FairyError):
            backup_state(self.home, target)
        self.assertFalse((target / "manifest.json").exists())

    def test_single_event_reply_uses_one_verified_prestate_and_exact_commit_sequence(self) -> None:
        observed = []
        body = change(
            self.store,
            (self.owner,),
            [record(self.owner, "feedback", "feedback", {"text": "A fixed occurrence", "kind": "comment"})],
        )

        def build(history: GraphHistory) -> Commit:
            observed.append(history.head(self.owner.value()))
            return parse_commit(body)

        saved = self.store.commit(
            build, authority=CommitAuthority(frozenset({"feedback"}), frozenset(), frozenset({self.owner}))
        )
        self.assertEqual(observed, [{"commit": self.created.digest, "seq": 1}])
        later = change(
            self.store,
            (self.owner,),
            [record(self.owner, "later", "feedback", {"text": "A later occurrence", "kind": "comment"})],
        )
        save(self.store, later, writers=("feedback",), write=(self.owner,))
        self.assertEqual(saved.value()["footprints"][0]["next_seq"], 2)
        self.assertEqual(self.store.graph().head(self.owner.value())["seq"], 3)
        self.store.connection.execute(
            "UPDATE graph_commits SET payload = ? WHERE digest = ?", (b"{}", self.created.digest)
        )
        with self.assertRaises(FairyError):
            save(self.store, later, writers=("feedback",), write=(self.owner,))

    def test_backup_restore_retains_documents_pins_pending_calls_and_delivery(self) -> None:
        pair = captured_pair(self.store)
        definition = {
            "name": "fixture.read",
            "admission": "context",
            "effect": "read",
            "description": "Synthetic retained context contract",
            "inputSchema": {"type": "object"},
        }
        contract = self.store.put(canonical(definition))
        call = record(
            self.owner,
            "call",
            "call",
            {
                "capability": "fixture.read",
                "contract_ref": contract,
                "parameters": {},
                "refs": [],
                "admission": "context",
                "effect": "read",
                "counted": True,
                "operation": "fixture.read:" + digest(canonical({})),
                "reconciler": None,
            },
        )
        call_ref = save(
            self.store,
            change(
                self.store,
                (self.owner,),
                [call],
                [
                    relation(
                        "call-agreement",
                        "call.agreement",
                        "call",
                        self.created.reference("agreement").value(),
                    ),
                    relation(
                        "call-epoch",
                        "call.confirmation_epoch",
                        "call",
                        self.created.reference("created").value(),
                    ),
                ],
            ),
            writers=("invoke",),
            write=(self.owner,),
        )
        ref, member = self.content()
        save(self.store, self.progress(member), writers=("prepare-delivery",), write=(self.owner,))
        self.store.set_projection(
            epoch="synthetic", generation=1, profile="synthetic", table_name="derived", lance_version=1
        )
        (self.home / "viewer_runtime").mkdir()
        (self.home / "viewer_runtime" / "private-descriptor").write_text(
            "synthetic-only secret", encoding="utf-8"
        )
        before = audit_state(self.home)
        backup = self.backup()
        manifest = parse_json((backup / "manifest.json").read_text())
        self.assertEqual(manifest["format"], 2)
        self.assertEqual(manifest["store_id"], self.store.store_id)
        self.assertIn(contract, manifest["content"]["blobs"])
        self.assertIn(ref, manifest["content"]["blobs"])
        self.assertIn("viewer_runtime", manifest["excludes"])
        self.assertFalse((backup / "viewer_runtime").exists())
        recovered = self.root / "retained"
        self.assertEqual(restore_state(backup, recovered)["counts"], before)
        with GraphRead.open(recovered, task=self.owner.key) as reader:
            self.assertEqual(reader.resolve(call_ref.reference("call"))["value"]["contract_ref"], contract)
        restored = Store.read_only(recovered)
        try:
            self.assertEqual(restored.store_id, self.store.store_id)
            self.assertIsNone(restored.projection())
            self.assertEqual(restored.get(ref), b"captured value")
            self.assertEqual(restored.graph().proof(), self.store.graph().proof())
        finally:
            restored.close()
        self.assertEqual(
            audit_document(recovered, pair["document"]["document"], task=pair["source"].key)["seq"], 2
        )
        self.assertFalse((recovered / "viewer_runtime").exists())

    def test_main_first_backup_keeps_later_archive_superset(self) -> None:
        pair = captured_pair(self.store)
        original = _maintenance._copy_database
        later = []

        def interleave(source: Path, target: Path, deadline: float) -> None:
            original(source, target, deadline)
            if source.name == "workshop.sqlite3":
                body = change(
                    self.store,
                    (self.owner,),
                    [record(self.owner, "late", "feedback", {"text": "After main cut", "kind": "comment"})],
                )
                later.append(save(self.store, body, writers=("feedback",), write=(self.owner,)).digest)
                freeze(self.home, {"later": "append-only superset"}, task=self.owner.key)

        target = self.root / "ordered"
        with patch.object(_maintenance, "_copy_database", interleave):
            backup_state(self.home, target)
        self.assertEqual(audit_state(target)["documents"], 2)
        manifest = parse_json((target / "manifest.json").read_text())
        self.assertNotIn(later[0], manifest["commits"])
        self.assertIn(pair["shared"].digest, manifest["commits"])
        self.assertTrue(verify_backup(target)["verified"])

    def test_failed_restore_keeps_marker_and_blocks_normal_store_before_ddl(self) -> None:
        backup = self.backup()
        target = self.root / "interrupted"
        original = _maintenance._inspect

        def interrupted(home: Path, *, allow_pending: bool = False) -> tuple[dict[str, Any], dict[str, Any]]:
            if home == target:
                raise OSError("controlled post-copy interruption")
            return original(home, allow_pending=allow_pending)

        with patch.object(_maintenance, "_inspect", interrupted), self.assertRaises(OSError):
            restore_state(backup, target)
        self.assertTrue((target / "restore.pending").is_file())
        before = (target / "workshop.sqlite3").read_bytes()
        for factory in (Store, lambda path: GraphRead.open(path, task=self.owner.key), Workshop):
            with self.assertRaises(FairyError):
                factory(target)
            self.assertEqual((target / "workshop.sqlite3").read_bytes(), before)

    def test_manifest_mutations_existing_destination_and_missing_ref_refuse(self) -> None:
        ref, member = self.content()
        save(self.store, self.progress(member), writers=("prepare-delivery",), write=(self.owner,))
        backup = self.backup()
        path = backup / "manifest.json"
        original = path.read_bytes()
        manifest = parse_json(original.decode())
        variants = [
            {**manifest, "extra": True},
            {**manifest, "format": 1},
            {**manifest, "format": 2.0},
            {**manifest, "store": 10},
            {**manifest, "commits": []},
            {**manifest, "content": {"blobs": [], "documents": []}},
            {**manifest, "files": {"../escape": {"bytes": 0, "sha256": "0" * 64}}},
        ]
        floating = copy.deepcopy(manifest)
        floating["files"]["workshop.sqlite3"]["bytes"] = float(floating["files"]["workshop.sqlite3"]["bytes"])
        variants.append(floating)
        for value in variants:
            path.write_bytes(canonical(value))
            with self.subTest(value=value), self.assertRaises(FairyError):
                verify_backup(backup)
        path.write_bytes(original)
        (backup / "unexpected").touch()
        with self.assertRaises(FairyError):
            verify_backup(backup)
        (backup / "unexpected").unlink()
        with self.assertRaises(FileExistsError):
            backup_state(self.home, backup)
        with self.assertRaises(FileExistsError):
            restore_state(backup, self.home)
        self.store.connection.execute("DELETE FROM blobs WHERE ref = ?", (ref,))
        with self.assertRaises(FairyError):
            audit_state(self.home)

    def test_linked_backup_file_is_refused(self) -> None:
        backup = self.backup()
        path = backup / "workshop.sqlite3"
        saved = self.root / "saved.sqlite3"
        path.rename(saved)
        self.symlink(path, saved)
        with self.assertRaises(FairyError):
            verify_backup(backup)

    def test_typed_locator_archive_and_asset_metadata_corruption_refuse(self) -> None:
        pair = captured_pair(self.store)
        self.store.connection.execute("UPDATE graph_records SET kind = 'other'")
        with self.assertRaises(FairyError):
            audit_state(self.home)
        self.store.rebuild_indexes()
        connection = sqlite3.connect(self.home / "documents.sqlite3")
        try:
            connection.execute("DELETE FROM nodes WHERE ref = ?", (pair["document"]["document"],))
            connection.commit()
        finally:
            connection.close()
        with self.assertRaises(FairyError):
            audit_state(self.home)
        with self.assertRaises(FairyError):
            self.store.rebuild_indexes()

    def test_backup_deadline_preserves_partial_without_manifest_and_source_bytes(self) -> None:
        before = (self.home / "workshop.sqlite3").read_bytes()
        target = self.root / "timeout"
        with (
            patch.object(
                _maintenance,
                "time",
                SimpleNamespace(monotonic=Mock(side_effect=[0, LIMITS.backup_deadline_seconds + 1])),
            ),
            self.assertRaises(FairyError) as caught,
        ):
            backup_state(self.home, target)
        self.assertEqual(caught.exception.code, "storage_busy")
        self.assertTrue((target / "workshop.sqlite3").is_file())
        self.assertFalse((target / "manifest.json").exists())
        self.assertEqual((self.home / "workshop.sqlite3").read_bytes(), before)

    def test_manifest_byte_budget_refuses_without_publishing_or_modifying_source(self) -> None:
        before = (self.home / "workshop.sqlite3").read_bytes()
        target = self.root / "manifest-budget"
        with (
            patch.object(_maintenance, "LIMITS", replace(LIMITS, backup_manifest_bytes=1)),
            self.assertRaises(FairyError),
        ):
            backup_state(self.home, target)
        self.assertTrue(target.is_dir())
        self.assertFalse((target / "manifest.json").exists())
        self.assertEqual((self.home / "workshop.sqlite3").read_bytes(), before)

    def test_missing_participant_history_and_forked_restore_are_rejected(self) -> None:
        pair = captured_pair(self.store)
        backup = self.backup()
        restored_home = self.root / "fork"
        restore_state(backup, restored_home)
        other = Store(restored_home)
        try:
            body = change(
                other,
                (self.owner,),
                [record(self.owner, "fork", "feedback", {"text": "Restored branch", "kind": "comment"})],
            )
            fork = save(other, body, writers=("feedback",), write=(self.owner,))
        finally:
            other.close()
        body = change(
            self.store,
            (self.owner,),
            [record(self.owner, "fork", "feedback", {"text": "Original branch", "kind": "comment"})],
        )
        original = save(self.store, body, writers=("feedback",), write=(self.owner,))
        self.assertNotEqual(fork.reference("fork"), original.reference("fork"))
        self.store.connection.execute(
            "INSERT INTO graph_commits VALUES (?, ?)", (fork.digest, fork.payload_bytes)
        )
        with self.assertRaises(FairyError):
            audit_state(self.home)
        self.store.connection.execute("DELETE FROM graph_commits WHERE digest = ?", (fork.digest,))
        self.store.connection.execute("DELETE FROM graph_commits WHERE digest = ?", (pair["closed"].digest,))
        with self.assertRaises(FairyError):
            audit_state(self.home)
        with self.assertRaises(FairyError):
            self.store.rebuild_indexes()

    def test_read_only_management_does_not_repair_or_create_sources(self) -> None:
        absent = self.root / "absent"
        for operation in (audit_state, lambda path: backup_state(path, self.root / "not-created")):
            with self.assertRaises(FairyError):
                operation(absent)
        self.assertFalse(absent.exists())
        self.assertFalse((self.root / "not-created").exists())
        before = {path.name: path.read_bytes() for path in self.home.iterdir() if path.is_file()}
        audit_state(self.home)
        self.assertEqual(
            before, {path.name: path.read_bytes() for path in self.home.iterdir() if path.is_file()}
        )
        self.store.connection.execute("DROP TABLE graph_heads")
        with self.assertRaises(FairyError):
            audit_state(self.home)
        names = {row[0] for row in self.store.connection.execute("SELECT name FROM sqlite_master")}
        self.assertNotIn("graph_heads", names)
