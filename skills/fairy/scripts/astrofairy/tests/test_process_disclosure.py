from __future__ import annotations

import copy
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, suppress
from dataclasses import replace
from pathlib import Path
from threading import Barrier
from typing import Any, cast
from unittest.mock import Mock, patch

from astrofairy._contracts import canonical, digest
from astrofairy._documents import audit_archive, freeze
from astrofairy._errors import FairyError
from astrofairy._graph import (
    Commit,
    CommitAuthority,
    GraphRead,
    Owner,
    _read_operation,
    expand_reference,
    library_slot,
    model_identity,
    model_manifest,
    parse_commit,
    validate,
)
from astrofairy._graph_batch import GraphBatch
from astrofairy._library import Library
from astrofairy._library_codec import disclosure_roots
from astrofairy._library_policy import LibraryView, control_command, control_kinds, control_operation
from astrofairy._limits import LIMITS, Budget
from astrofairy._maintenance import audit_state, backup_state, restore_state, verify_backup
from astrofairy._presentation import read_document
from astrofairy._record_codecs import CodecContext, codec_kinds
from astrofairy._runtime import Workshop
from astrofairy._share_files import write_bundle
from astrofairy._store import Store
from astrofairy.tests._share_support import ControlledSharing
from astrofairy.tests._support import WorkshopTest

STORE = "b" * 32
OWNER = {"type": "library", "scope": "personal"}
PACKAGE = {"store": STORE, "commit": "c" * 64, "key": "package"}


class SharingPortTests(WorkshopTest):
    def setUp(self) -> None:
        super().setUp()
        self.host = ControlledSharing(self.workshop)
        self.library = self.workshop.library
        self.package = self.library.propose(self.proposal())
        self.occurrence = self.library.view().record(self.package)["ref"]

    def prepare(self) -> dict[str, Any]:
        return self.library.prepare_share(self.occurrence, "Explicit controlled purpose", self.host.context())

    def allow(self) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
        prepared = self.prepare()
        command = self.host.command(prepared["offer_ref"])
        result = self.library.disclosure(command, self.host.original, context=self.host.context())
        return prepared, command, result["record"]

    def test_complete_review_external_bundle_and_original_package_are_exact(self) -> None:
        prepared, _command, decision = self.allow()
        raw = self.library.export(decision, self.host.context())
        original = self.library.get(self.package)
        expected = {"format": 2, "source_ref": self.package, "ref": self.package, "package": original}
        self.assertEqual(raw, canonical(expected))
        review = read_document(self.home, prepared["review"]["document"], pointer="/bundle")
        self.assertEqual(json.loads(review["text"]), expected)
        self.assertEqual(self.host.admissions[-1]["offer"]["purpose"], "Explicit controlled purpose")
        self.assertEqual(self.library.get(self.package), original)
        self.assertEqual(self.library.status(self.package), "candidate")

    def test_local_conversion_requires_independent_grant_and_only_direct_blobs(self) -> None:
        captured = self.home.parent / "captured.txt"
        captured.write_bytes(b"Private original task text stays local")
        task = self.workshop.start("Task with independently granted captured input", inputs=[captured])
        history = self.workshop.store.graph()
        content = next(
            record
            for record in history.records()
            if record["kind"] == "content" and record["owner"] == Owner("task", task).value()
        )
        proposal = self.proposal()
        proposal["evidence"] = [
            {"id": "local", "type": "local", "records": [content["ref"]], "note": "Keep this note"}
        ]
        proposal.update(
            applicability={"use_when": ["Explicit condition"]},
            dependencies=["Declared dependency"],
            invalidation=["Declared invalidation"],
        )
        ref = self.library.propose(proposal)
        occurrence = self.library.view().record(ref)["ref"]
        with self.assertRaises(FairyError):
            self.library.prepare_share(occurrence, "Share exact guide", self.host.context())
        self.host.tasks.add(task)
        prepared = self.library.prepare_share(occurrence, "Share exact guide", self.host.context())
        command = self.host.command(prepared["offer_ref"])
        decision = self.library.disclosure(command, self.host.original, context=self.host.context())["record"]
        actual = json.loads(self.library.export(decision, self.host.context()))
        original = self.library.get(ref)
        expected = copy.deepcopy(original)
        expected["evidence"] = [
            {
                "id": "local",
                "type": "external",
                "note": "Keep this note",
                "source": canonical(
                    {
                        "format": 1,
                        "claim": "sender-declared",
                        "package_ref": ref,
                        "evidence_id": "local",
                        "record_refs": [content["ref"]],
                        "content_refs": [content["value"]["ref"]],
                        "locally_verifiable": False,
                    }
                ).decode("utf-8"),
            }
        ]
        self.assertEqual(
            actual,
            {"format": 2, "source_ref": ref, "ref": digest(canonical(expected)), "package": expected},
        )
        self.assertEqual(self.library.get(ref), original)
        self.assertNotIn("Private original task text", canonical(actual).decode("utf-8"))
        self.host.tasks.clear()
        with self.assertRaises(FairyError):
            self.library.export(decision, self.host.context())
        revoke = self.host.command(
            prepared["offer_ref"], "revoke-unreadable", decision="revoke", expected=decision
        )
        self.assertTrue(self.library.disclosure(revoke, self.host.original)["current_effective"])

    def test_direct_typed_member_root_matches_store_inventory_and_transport(self) -> None:
        task = self.workshop.start("Share exact declared delivery Member provenance")
        output = self.produce(task, publish=False)
        self.workshop.prepare_delivery(
            task,
            {"members": [{"path": output["path"], "role": "main", "media_type": output["media_type"]}]},
            expected_context=self.workshop.state(task).context,
        )
        progress = next(
            item for item in self.workshop.store.graph().records() if item["kind"] == "delivery.progress"
        )
        self.host.tasks.add(task)
        proposal = self.proposal()
        proposal["evidence"] = [
            {"id": "member", "type": "local", "records": [progress["ref"]], "note": "Direct typed Member"}
        ]
        package = self.library.propose(proposal)
        original = self.library.get(package)
        prepared = self.library.prepare_share(
            self.library.view().record(package)["ref"], "Share direct typed Member", self.host.context()
        )
        command = self.host.command(prepared["offer_ref"])
        decision = self.library.disclosure(command, self.host.original, context=self.host.context())["record"]
        bundle = json.loads(self.library.export(decision, self.host.context()))
        descriptor = json.loads(bundle["package"]["evidence"][0]["source"])
        self.assertEqual(descriptor["content_refs"], [progress["value"]["member"]["ref"]])
        self.assertEqual(descriptor["record_refs"], [progress["ref"]])
        self.assertIn(
            descriptor["content_refs"][0], self.workshop.store.verify_roots(self.workshop.store.graph())[0]
        )
        self.assertEqual(self.library.get(package), original)

    def test_relay_and_current_context_are_separate_and_nonclear_refuses(self) -> None:
        prepared = self.prepare()
        command = self.host.command(prepared["offer_ref"])
        before = self.workshop.store.graph().proof()
        for privacy in ("restricted", "unknown"):
            self.host.privacy = privacy
            with self.subTest(privacy=privacy), self.assertRaises(FairyError):
                self.library.disclosure(command, self.host.original, context=self.host.context())
        with self.assertRaises(FairyError):
            self.library.disclosure(command, self.host.original)
        self.host.privacy = "clear"
        with self.assertRaises(FairyError):
            self.library.disclosure(
                {**command, "text": "A model paraphrase"}, self.host.original, context=self.host.context()
            )
        self.assertEqual(self.workshop.store.graph().proof(), before)

    def test_revoke_replay_conflict_and_read_only_original_id_recovery(self) -> None:
        prepared, command, decision = self.allow()
        revoke = self.host.command(prepared["offer_ref"], "withdraw", decision="revoke", expected=decision)
        current = self.library.disclosure(revoke, self.host.original)["record"]
        self.host.valid = False
        proof = self.workshop.store.graph().proof()
        replay = self.library.disclosure(command, self.host.original)
        self.assertEqual(replay, {"record": decision, "duplicate": True, "current_effective": False})
        self.assertEqual(self.library.recover_disclosure(command), replay)
        self.assertEqual(self.workshop.store.graph().proof(), proof)
        changed = {**command, "text": "Changed original input"}
        self.host.events[command["message_id"]] = changed
        with self.assertRaises(FairyError) as caught:
            self.library.disclosure(changed, self.host.original)
        self.assertEqual(caught.exception.code, "conflict")
        self.assertEqual(
            self.workshop.store.graph().semantic_heads(OWNER)["d." + prepared["offer_ref"]], current
        )

    def test_export_independent_oracle_detects_bad_strategy_that_still_outputs(self) -> None:
        prepared, _command, decision = self.allow()
        expected = self.library.export(decision, self.host.context())

        def oracle(raw: bytes) -> bool:
            history = self.workshop.store.graph()
            current = history.semantic_heads(OWNER).get("d." + prepared["offer_ref"])
            package = json.loads(raw)["package"]
            return (
                current == decision
                and self.host.valid
                and self.host.privacy == "clear"
                and raw == expected
                and package == self.library.get(self.package)
            )

        self.assertTrue(oracle(expected))
        revoke = self.host.command(prepared["offer_ref"], "withdraw", decision="revoke", expected=decision)
        self.library.disclosure(revoke, self.host.original)
        with self.assertRaises(FairyError):
            self.library.export(decision, self.host.context())
        with patch.object(Library, "export", return_value=expected):
            wrong = self.library.export(decision, self.host.context())
            self.assertEqual(wrong, expected)
            self.assertFalse(oracle(wrong))

    def test_current_privacy_validity_whole_value_and_identity_rechecked_at_export(self) -> None:
        _prepared, _command, decision = self.allow()
        for state in ("restricted", "unknown"):
            self.host.privacy = state
            with self.subTest(privacy=state), self.assertRaises(FairyError):
                self.library.export(decision, self.host.context())
        self.host.privacy = "clear"
        self.host.valid = False
        with self.assertRaises(FairyError):
            self.library.export(decision, self.host.context())
        self.host.valid = True
        with self.assertRaises(FairyError):
            self.library.export(self.occurrence, self.host.context())
        with self.assertRaises(FairyError):
            self.library.export(decision, replace(self.host.context(), store="f" * 32))
        real = self.library._share_value

        def changed(*args: Any) -> dict[str, Any]:
            bundle = real(*args)
            bundle["package"]["summary"] += "changed"
            return bundle

        with patch.object(self.library, "_share_value", side_effect=changed), self.assertRaises(FairyError):
            self.library.export(decision, self.host.context())

    def test_revocation_before_final_admission_blocks_and_after_only_future_admissions(self) -> None:
        prepared, _command, decision = self.allow()
        context = self.host.context()

        @contextmanager
        def before(binding: dict[str, Any]) -> Any:
            with Workshop(self.home) as other:
                command = self.host.command(
                    prepared["offer_ref"], "before-lp", decision="revoke", expected=decision
                )
                other.library.disclosure(command, self.host.original)
            with context.admission(binding) as privacy:
                yield privacy

        with self.assertRaises(FairyError):
            self.library.export(decision, replace(context, admission=before))
        current = self.library.recover_disclosure(self.host.events["before-lp"])["record"]
        fresh = self.host.command(prepared["offer_ref"], "allow-again", expected=current)
        decision = self.library.disclosure(fresh, self.host.original, context=self.host.context())["record"]

        @contextmanager
        def after(binding: dict[str, Any]) -> Any:
            with context.admission(binding) as privacy:
                yield privacy
            with Workshop(self.home) as other:
                command = self.host.command(
                    prepared["offer_ref"], "after-lp", decision="revoke", expected=decision
                )
                other.library.disclosure(command, self.host.original)

        raw = self.library.export(decision, replace(context, admission=after))
        self.assertEqual(json.loads(raw)["source_ref"], self.package)
        with self.assertRaises(FairyError):
            self.library.export(decision, self.host.context())

    def test_host_admission_cannot_suppress_kernel_revocation_refusal(self) -> None:
        prepared, _command, decision = self.allow()

        @contextmanager
        def suppressing_host(_binding: dict[str, Any]) -> Any:
            with Workshop(self.home) as other:
                command = self.host.command(
                    prepared["offer_ref"], "suppress-at-lp", decision="revoke", expected=decision
                )
                other.library.disclosure(command, self.host.original)
            with suppress(FairyError):
                yield "clear"

        with self.assertRaises(FairyError):
            self.library.export(decision, replace(self.host.context(), admission=suppressing_host))

    def test_final_sqlite_wait_uses_remaining_operation_deadline(self) -> None:
        from astrofairy._graph import _READ_DEADLINE  # noqa: PLC0415 - exercise real SQLite lock with the existing deadline.

        _prepared, _command, decision = self.allow()
        context = self.host.context()
        waiting = self.workshop.store.connection.execute("PRAGMA busy_timeout").fetchone()[0]

        @contextmanager
        def locked(binding: dict[str, Any]) -> Any:
            with Workshop(self.home) as other, context.admission(binding) as privacy:
                other.store.connection.execute("BEGIN IMMEDIATE")
                try:
                    yield privacy
                finally:
                    other.store.connection.execute("ROLLBACK")

        started = time.monotonic()
        token = _READ_DEADLINE.set(started + 0.25)
        try:
            with self.assertRaises(FairyError):
                self.library.export(decision, replace(context, admission=locked))
        finally:
            _READ_DEADLINE.reset(token)
        self.assertLess(time.monotonic() - started, 2)
        self.assertEqual(self.workshop.store.connection.execute("PRAGMA busy_timeout").fetchone()[0], waiting)

    def test_export_rejects_body_tampering_even_with_matching_transport_digest(self) -> None:
        _prepared, _command, decision = self.allow()
        original = self.library._share_value

        def mutated(*args: Any) -> dict[str, Any]:
            value = original(*args)
            value["package"]["summary"] = "A different full value"
            value["ref"] = digest(canonical(value["package"]))
            return value

        with patch.object(self.library, "_share_value", side_effect=mutated), self.assertRaises(FairyError):
            self.library.export(decision, self.host.context())

    def test_real_commit_ack_loss_recovers_fact_read_only_without_reexecution(self) -> None:
        prepared = self.prepare()
        command = self.host.command(prepared["offer_ref"])
        actual = self.workshop.store.connection

        class LostAck:
            def __getattr__(self, name: str) -> Any:
                return getattr(actual, name)

            def execute(self, sql: str, *args: Any) -> Any:
                result = actual.execute(sql, *args)
                if sql == "COMMIT":
                    raise sqlite3.OperationalError("Synthetic lost COMMIT acknowledgement")
                return result

        self.workshop.store.connection = cast("sqlite3.Connection", LostAck())
        try:
            with self.assertRaises(FairyError) as caught:
                self.library.disclosure(command, self.host.original, context=self.host.context())
            self.assertEqual(caught.exception.details["committed"], "unknown")
        finally:
            self.workshop.store.connection = actual
        proof = self.workshop.store.graph().proof()
        recovered = self.library.recover_disclosure(command)
        self.assertTrue(recovered["current_effective"])
        self.assertEqual(self.workshop.store.graph().proof(), proof)

    def test_host_post_commit_failure_keeps_true_and_read_only_recovery(self) -> None:
        prepared = self.prepare()
        command = self.host.command(prepared["offer_ref"])
        context = self.host.context()

        @contextmanager
        def lost_completion(binding: dict[str, Any]) -> Any:
            with context.admission(binding) as privacy:
                yield privacy
            raise OSError("Synthetic host completion failure after actual SQLite COMMIT")

        with self.assertRaises(FairyError) as caught:
            self.library.disclosure(
                command, self.host.original, context=replace(context, admission=lost_completion)
            )
        self.assertTrue(caught.exception.details["committed"] is True)
        self.assertTrue(self.library.recover_disclosure(command)["current_effective"])

    def test_large_profile_review_import_four_identities_and_typed_backup_restore(self) -> None:
        value = self.proposal()
        evidence_id = value["evidence"][0]["id"]
        value.update(
            kind="profile",
            content={
                "format": 1,
                "entries": [
                    {
                        "key": "guidance",
                        "guidance": "Preserve every approved guidance field. " * 1000,
                        "applicability": {"use_when": ["Explicit condition"]},
                        "evidence_ids": [evidence_id],
                        "nature": "standing_user_instruction",
                    }
                ],
            },
            dependencies=["Declared dependency"],
            invalidation=["Declared invalidation"],
        )
        ref = self.library.propose(value)
        package = self.library.get(ref)
        occurrence = self.library.view().record(ref)["ref"]
        prepared = self.library.prepare_share(occurrence, "Complete large profile", self.host.context())
        pointer = "/bundle/package/content/entries/0/guidance"
        reviewed = read_document(
            self.home, prepared["review"]["document"], pointer=pointer, offset=25000, limit=1000
        )
        expected_text = canonical(value["content"]["entries"][0]["guidance"]).decode("utf-8")
        self.assertEqual(reviewed["text"], expected_text[25000:26000])
        command = self.host.command(prepared["offer_ref"])
        decision = self.library.disclosure(command, self.host.original, context=self.host.context())["record"]
        raw = self.library.export(decision, self.host.context())
        self.assertEqual(json.loads(raw)["package"], package)
        bundle = json.loads(raw)
        self.assertEqual(bundle["source_ref"], ref)
        self.assertEqual(bundle["ref"], digest(canonical(package)))
        with Workshop(self.home.parent / "profile-receiver") as receiver:
            local = receiver.library.import_bundle(raw)
            local_occurrence = receiver.library.view().record(local)
            provenance = local_occurrence["value"]["import_source"]
            self.assertEqual(
                provenance,
                {
                    "source_ref": ref,
                    "transport_ref": bundle["ref"],
                    "bundle_ref": digest(raw),
                },
            )
            self.assertEqual(local, digest(canonical(receiver.library.get(local))))
            before = receiver.store.graph().proof()
            self.assertEqual(receiver.library.import_bundle(raw), local)
            self.assertEqual(receiver.store.graph().proof(), before)
            self.assertEqual(receiver.library.status(local), "candidate")
            self.assertFalse(
                any(
                    record["kind"] in {"asset.disclosure", "asset.activation"}
                    for record in receiver.store.graph().records()
                )
            )
        backup = self.home.parent / "port-backup"
        backup_state(self.home, backup)
        verify_backup(backup)
        restored = self.home.parent / "port-restored"
        restore_state(backup, restored)
        with Workshop(restored) as receiver:
            restored_host = ControlledSharing(receiver)
            self.assertEqual(receiver.library.export(decision, restored_host.context()), raw)
            self.assertEqual(receiver.library.get(ref), package)

    def test_actual_disclosure_ports_serialize_same_offer_cas_across_connections(self) -> None:
        prepared = self.prepare()
        barrier = Barrier(2)

        def contend(identity: str) -> str:
            with Workshop(self.home) as workshop:
                host = ControlledSharing(workshop)
                command = host.command(prepared["offer_ref"], identity)
                barrier.wait(timeout=30)
                try:
                    workshop.library.disclosure(command, host.original, context=host.context())
                except FairyError as exc:
                    return exc.code
                return "committed"

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(contend, ["actual-port-a", "actual-port-b"]))
        self.assertCountEqual(outcomes, ["committed", "stale"])

    def test_actual_source_reads_share_one_budget_and_deadline_across_records(self) -> None:
        captured = [self.home.parent / "first.txt", self.home.parent / "second.txt"]
        for index, path in enumerate(captured):
            path.write_bytes(("Synthetic captured input " + str(index)).encode("utf-8"))
        task = self.workshop.start("Two independently granted source records", inputs=captured)
        self.host.tasks.add(task)
        records = [
            item["ref"]
            for item in self.workshop.store.graph().records()
            if item["kind"] == "content" and item["owner"] == Owner("task", task).value()
        ]
        proposal = self.proposal()
        proposal["evidence"] = [{"id": "local", "type": "local", "records": records, "note": "Two sources"}]
        ref = self.library.propose(proposal)
        occurrence = self.library.view().record(ref)["ref"]
        budgets: list[tuple[Budget, float]] = []

        def limited(root: str, budget: Budget, deadline: float) -> bytes:
            budgets.append((budget, deadline))
            budget.charge("read_commit_bytes", LIMITS.read_commit_bytes // 2 + 1)
            return self.host.read(root, budget, deadline)

        with self.assertRaises(FairyError):
            self.library.prepare_share(
                occurrence, "Shared budget", replace(self.host.context(), read_blob=limited)
            )
        self.assertEqual(len(budgets), 2)
        self.assertIs(budgets[0][0], budgets[1][0])
        self.assertEqual(budgets[0][1], budgets[1][1])
        self.assertTrue(budgets[0][0].exhausted)

    def test_trusted_registry_compilation_checks_unselected_commands_and_definitions(self) -> None:
        from astrofairy._graph import _verified_schema_registry  # noqa: PLC0415 - independent malformed registry probes.

        original = model_manifest()
        for defect in ("definition", "command"):
            malformed = copy.deepcopy(original)
            if defect == "definition":
                malformed["kinds"]["definitions"]["DisclosureOffer"]["unknown-schema-keyword"] = True
            else:
                malformed["commands"]["synthetic-unused"] = {
                    "schema": {"$ref": "https://invalid.example/schema"}
                }
            with (
                self.subTest(defect=defect),
                patch("astrofairy._graph._model", return_value=malformed),
                patch("astrofairy._graph.model_manifest", return_value=copy.deepcopy(malformed)),
                self.assertRaises(FairyError),
            ):
                _verified_schema_registry.__wrapped__()

    @unittest.skipUnless(hasattr(os, "O_PATH"), "Linux pinned-file sharing backend")
    def test_real_file_backend_creation_retake_and_private_regular_refusals(self) -> None:
        _prepared, _command, decision = self.allow()
        data = self.library.export(decision, self.host.context())
        target = self.home.parent / "bundle.json"
        self.assertEqual(write_bundle(target, data)["status"], "created")
        self.assertEqual(write_bundle(target, data)["status"], "verified-existing")
        with self.assertRaises(FairyError):
            write_bundle(target, data + b"x")
        target.chmod(0o644)
        with self.assertRaises(FairyError):
            write_bundle(target, data)
        directory = self.home.parent / "directory"
        directory.mkdir()
        link = self.home.parent / "link"
        link.symlink_to(target)
        fifo = self.home.parent / "fifo"
        os.mkfifo(fifo, 0o600)
        for path in (directory, link, fifo):
            with self.subTest(path=path.name), self.assertRaises(FairyError):
                write_bundle(path, data)

    @unittest.skipUnless(hasattr(os, "O_PATH"), "Linux pinned-file sharing backend")
    def test_file_partial_lost_ack_and_identity_switch_preserve_unknown(self) -> None:
        data = b"exact admitted synthetic bytes"
        partial = self.home.parent / "partial"
        real_write = os.write
        writes = 0

        def broken(descriptor: int, chunk: bytes) -> int:
            nonlocal writes
            writes += 1
            if writes > 1:
                raise OSError("Synthetic write loss")
            return real_write(descriptor, chunk[:3])

        with patch("astrofairy._share_files.os.write", side_effect=broken):
            self.assertEqual(write_bundle(partial, data)["status"], "unknown")
        self.assertEqual(partial.read_bytes(), data[:3])
        with self.assertRaises(FairyError):
            write_bundle(partial, data)
        complete = self.home.parent / "complete"
        with patch("astrofairy._share_files.os.fsync", side_effect=OSError("Synthetic lost acknowledgement")):
            self.assertEqual(write_bundle(complete, data)["status"], "unknown")
        self.assertEqual(write_bundle(complete, data)["status"], "verified-existing")
        real_open = os.open

        def switched(path: Any, flags: int, *args: Any, **kwargs: Any) -> int:
            if path == "complete":
                complete.rename(self.home.parent / "held-original")
                complete.write_bytes(data)
                complete.chmod(0o600)
            return real_open(path, flags, *args, **kwargs)

        with patch("astrofairy._share_files.os.open", side_effect=switched), self.assertRaises(FairyError):
            write_bundle(complete, data)

    @unittest.skipUnless(hasattr(os, "O_PATH"), "Linux pinned-file sharing backend")
    def test_outer_parent_close_uncertainty_covers_creation_and_existing_verification(self) -> None:
        target = self.home.parent / "parent-close.json"
        data = b"Exact synthetic admitted file bytes"
        actual_open, actual_close = os.open, os.close
        for _phase in ("creation", "existing-verification"):
            outer: int | None = None
            fired = 0

            def opened(path: Any, flags: int, *args: Any, **kwargs: Any) -> int:
                nonlocal outer
                descriptor = actual_open(path, flags, *args, **kwargs)
                if path == target.name:
                    outer = kwargs["dir_fd"]
                return descriptor

            def closed(descriptor: int) -> None:
                nonlocal fired, outer
                final_parent = descriptor == outer
                actual_close(descriptor)
                if final_parent:
                    outer = None
                    fired += 1
                    raise OSError("Synthetic lost outer-parent final close acknowledgement")

            with (
                patch("astrofairy._share_files.os.open", side_effect=opened),
                patch("astrofairy._share_files.os.close", side_effect=closed),
            ):
                result = write_bundle(target, data)
            self.assertEqual(fired, 1)
            self.assertEqual(result["status"], "unknown")
            self.assertIn("read-only", result["recovery"])
            self.assertEqual(target.read_bytes(), data)
            self.assertEqual(target.stat().st_mode & 0o777, 0o600)
            self.assertEqual(write_bundle(target, data)["status"], "verified-existing")

    @unittest.skipUnless(hasattr(os, "O_PATH"), "Linux pinned-file sharing backend")
    def test_creation_before_descriptor_acknowledgement_is_unknown_and_never_resumed(self) -> None:
        target = self.home.parent / "create-ack.json"
        data = b"Complete admitted bytes"
        actual_open = os.open
        held: list[int] = []

        def unacknowledged(path: Any, flags: int, *args: Any, **kwargs: Any) -> int:
            descriptor = actual_open(path, flags, *args, **kwargs)
            if path == target.name and flags & os.O_CREAT:
                held.append(descriptor)
                raise OSError("Synthetic lost exclusive creation acknowledgement")
            return descriptor

        try:
            with patch("astrofairy._share_files.os.open", side_effect=unacknowledged):
                result = write_bundle(target, data)
        finally:
            for descriptor in held:
                os.close(descriptor)
        self.assertEqual(len(held), 1)
        self.assertEqual(result["status"], "unknown")
        self.assertIn("read-only", result["recovery"])
        self.assertEqual(target.read_bytes(), b"")
        with self.assertRaises(FairyError) as caught:
            write_bundle(target, data)
        self.assertEqual(caught.exception.code, "conflict")
        self.assertEqual(target.read_bytes(), b"")

    def test_native_sharing_without_host_refuses_before_home_or_input_effects(self) -> None:
        for operation in ("prepare-share", "disclosure", "export"):
            home = self.home.parent / ("missing-host-" + operation)
            missing_input = self.home.parent / "not-consumed.json"
            argv = [
                sys.executable,
                "-B",
                "-m",
                "astrofairy",
                "--home",
                str(home),
                "assets",
                operation,
                str(missing_input),
            ]
            if operation == "export":
                argv.extend(["--out", str(self.home.parent / "not-created.json")])
            completed = subprocess.run(
                argv,
                capture_output=True,
                check=False,
                timeout=30,
                env={**os.environ, "ORT_DISABLE_TELEMETRY": "1", "PYTHONDONTWRITEBYTECODE": "1"},
            )
            self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
            self.assertEqual(json.loads(completed.stdout)["error"], "permission")
            self.assertFalse(home.exists())
            self.assertFalse(missing_input.exists())
        self.assertFalse((self.home.parent / "not-created.json").exists())

    @unittest.skipUnless(hasattr(os, "O_PATH"), "Linux pinned-file sharing backend")
    def test_native_cli_host_adapter_positive_and_fifo_refusal_are_bounded(self) -> None:
        events = self.home.parent / "controlled-events.json"
        events.write_bytes(b"{}")
        bootstrap = """import json,os,sys
from pathlib import Path
from astrofairy import Workshop
from astrofairy._cli import main
from astrofairy.tests._share_support import ControlledSharing
actual_open,actual_close=os.open,os.close
outer=[None]
held=[]
inject=Path(sys.argv[-1]).name=='native-close-loss.json' and not Path(sys.argv[-1]).exists()
create_fault=Path(sys.argv[-1]).name=='native-create-loss.json' and not Path(sys.argv[-1]).exists()
def opened(path,flags,*args,**kwargs):
    descriptor=actual_open(path,flags,*args,**kwargs)
    if path=='native-close-loss.json':outer[0]=kwargs['dir_fd']
    if create_fault and path=='native-create-loss.json' and flags & os.O_CREAT:
        held.append(descriptor)
        raise OSError('Synthetic lost exclusive creation acknowledgement')
    return descriptor
def closed(descriptor):
    final_parent=descriptor==outer[0]
    actual_close(descriptor)
    if inject and final_parent:
        outer[0]=None
        raise OSError('Synthetic outer-parent close acknowledgement loss')
os.open,os.close=opened,closed
with Workshop(Path(sys.argv[1])) as source:
    host=ControlledSharing(source)
    host.events=json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
    try:
        status=main(['--home',sys.argv[1],*sys.argv[3:]],sharing_host=host.host)
    finally:
        for descriptor in held:actual_close(descriptor)
    raise SystemExit(status)
"""

        def run(*arguments: str) -> subprocess.CompletedProcess[bytes]:
            return subprocess.run(
                [sys.executable, "-B", "-c", bootstrap, str(self.home), str(events), "assets", *arguments],
                capture_output=True,
                check=False,
                timeout=30,
                env={**os.environ, "ORT_DISABLE_TELEMETRY": "1", "PYTHONDONTWRITEBYTECODE": "1"},
            )

        request = self.home.parent / "request.json"
        request.write_bytes(canonical({"package_ref": self.occurrence, "purpose": "Native controlled share"}))
        completed = run("prepare-share", str(request))
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        prepared = json.loads(completed.stdout)
        command = self.host.command(prepared["offer_ref"])
        events.write_bytes(canonical(self.host.events))
        original = self.home.parent / "original.json"
        original.write_bytes(canonical(command))
        completed = run("disclosure", str(original))
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        decision = self.home.parent / "decision.json"
        decision.write_bytes(canonical(json.loads(completed.stdout)["record"]))
        target = self.home.parent / "native-bundle.json"
        for outcome in ("created", "verified-existing"):
            completed = run("export", str(decision), "--out", str(target))
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            self.assertEqual(json.loads(completed.stdout)["status"], outcome)
        fifo = self.home.parent / "native-fifo"
        os.mkfifo(fifo, 0o600)
        completed = run("export", str(decision), "--out", str(fifo))
        self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
        self.assertEqual(json.loads(completed.stdout)["error"], "permission")
        uncertain = self.home.parent / "native-close-loss.json"
        completed = run("export", str(decision), "--out", str(uncertain))
        self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
        unknown = json.loads(completed.stdout)
        self.assertEqual(unknown["status"], "unknown")
        self.assertIn("read-only", unknown["recovery"])
        self.assertEqual(uncertain.read_bytes(), target.read_bytes())
        completed = run("export", str(decision), "--out", str(uncertain))
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertEqual(json.loads(completed.stdout)["status"], "verified-existing")
        partial = self.home.parent / "native-create-loss.json"
        completed = run("export", str(decision), "--out", str(partial))
        self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
        self.assertEqual(json.loads(completed.stdout)["status"], "unknown")
        self.assertEqual(partial.read_bytes(), b"")
        completed = run("export", str(decision), "--out", str(partial))
        self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
        self.assertEqual(json.loads(completed.stdout)["error"], "conflict")
        self.assertEqual(partial.read_bytes(), b"")
        with Workshop(self.home.parent / "receiver") as receiver:
            imported = receiver.library.import_bundle(target.read_bytes())
            self.assertEqual(receiver.library.status(imported), "candidate")
            self.assertFalse(
                any(record["kind"] == "asset.disclosure" for record in receiver.store.graph().records())
            )

    @unittest.skipUnless(hasattr(os, "O_PATH"), "Linux pinned-file sharing backend")
    def test_regular_to_fifo_race_is_pinned_without_opening_for_io(self) -> None:
        target = self.home.parent / "swap-to-fifo"
        target.write_bytes(b"exact")
        target.chmod(0o600)
        actual = os.open
        flags_seen = []

        def switch(path: Any, flags: int, *args: Any, **kwargs: Any) -> int:
            if path == "swap-to-fifo":
                flags_seen.append(flags)
                target.rename(self.home.parent / "original-regular")
                os.mkfifo(target, 0o600)
            return actual(path, flags, *args, **kwargs)

        with patch("astrofairy._share_files.os.open", side_effect=switch), self.assertRaises(FairyError):
            write_bundle(target, b"exact")
        self.assertEqual(flags_seen, [os.O_PATH | os.O_NOFOLLOW])

    @unittest.skipUnless(hasattr(os, "O_PATH"), "Linux pinned-file sharing backend")
    def test_cli_path_permission_and_lost_host_completion_remain_separate(self) -> None:
        from astrofairy._cli import _parser, _run  # noqa: PLC0415 - actual native adapter boundary.

        _prepared, _command, decision = self.allow()
        decision_file = self.home.parent / "decision.json"
        decision_file.write_bytes(canonical(decision))
        target = self.home.parent / "host-output.json"
        arguments = _parser().parse_args(
            ["--home", str(self.home), "assets", "export", str(decision_file), "--out", str(target)]
        )
        with self.assertRaises(FairyError):
            _run(arguments)
        self.host.path_allowed = False
        with self.assertRaises(FairyError):
            _run(arguments, sharing_host=self.host.host)
        self.assertFalse(target.exists())
        self.host.path_allowed = True

        @contextmanager
        def failed_completion(path: Path, binding: dict[str, Any]) -> Any:
            with self.host.output(path, binding):
                yield
            raise OSError("Synthetic lost host path completion acknowledgement")

        result = _run(arguments, sharing_host=replace(self.host.host, output_permission=failed_completion))
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["observed_status"], "created")
        expected = self.library.export(decision, self.host.context())
        self.assertEqual(target.read_bytes(), expected)
        self.assertEqual(write_bundle(target, expected)["status"], "verified-existing")


def fixture() -> tuple[dict[str, Any], list[dict[str, Any]], CodecContext, dict[str, Any]]:
    offer = {
        "format": 1,
        "store": STORE,
        "model": model_identity(),
        "nonce": "d" * 32,
        "package": PACKAGE,
        "bundle_ref": "e" * 64,
        "purpose": "Share this exact package",
    }
    offer_bytes = canonical(offer)
    command = {
        "op": "assets.disclosure",
        "offer_ref": digest(offer_bytes),
        "decision": "allow",
        "privacy": "clear",
        "text": "User text contains an unrelated hash " + "f" * 64,
        "message_id": "original-message",
        "expected_control": None,
    }
    command_bytes = canonical(command)
    blobs = {digest(command_bytes): command_bytes, digest(offer_bytes): offer_bytes}
    records = [
        {
            "key": "decision",
            "owner": OWNER,
            "kind": "asset.disclosure",
            "format": 1,
            "value": {key: command[key] for key in ("offer_ref", "decision", "privacy", "text")},
        },
        {
            "key": "input",
            "owner": OWNER,
            "kind": "content",
            "format": 1,
            "value": {"ref": digest(command_bytes), "bytes": len(command_bytes)},
        },
        {
            "key": "offer",
            "owner": OWNER,
            "kind": "content",
            "format": 1,
            "value": {"ref": digest(offer_bytes), "bytes": len(offer_bytes)},
        },
    ]
    relations = [
        {
            "key": role,
            "kind": "asset.disclosure." + role,
            "format": 1,
            "anchor": {"local": "decision"},
            "source": {"local": "decision"},
            "target": target,
            "value": {},
        }
        for role, target in [
            ("based_on", {"local": "input"}),
            ("disclosure_offer", {"local": "offer"}),
            ("package", PACKAGE),
        ]
    ]
    body = {
        "format": 1,
        "model": model_identity(),
        "store": STORE,
        "nonce": "a" * 32,
        "footprints": [{"owner": OWNER, "access": "write", "expected_head": None, "next_seq": 1}],
        "records": records,
        "relations": relations,
        "heads": [
            {
                "owner": OWNER,
                "slot": "d." + command["offer_ref"],
                "expected": None,
                "next": {"local": "decision"},
                "basis": [{"local": "input"}, {"local": "offer"}, PACKAGE],
            }
        ],
    }
    commit = parse_commit(body)
    expanded = {
        record["key"]: {**record, "ref": commit.reference(record["key"]).value()} for record in records
    }
    expanded["package"] = {
        "kind": "asset.package",
        "owner": OWNER,
        "value": {"package_ref": "f" * 64},
        "ref": PACKAGE,
    }
    edges = [
        {
            **edge,
            **{
                key: expand_reference(edge[key], STORE, commit.digest)
                for key in ("anchor", "source", "target")
            },
        }
        for edge in relations
    ]
    context = CodecContext(
        read=blobs.__getitem__,
        resolve=lambda ref: expanded[ref["key"]],
        home=Path(),
        history_at=None,
        commit_at=lambda _identity: commit,
    )
    return expanded["decision"], edges, context, command


class DisclosureContractTests(unittest.TestCase):
    def test_closed_schemas_registry_roles_and_budget_names(self) -> None:
        model = model_manifest()
        registry = model["policies"]["library_user_controls"]
        self.assertEqual(control_kinds(), {"asset.choice", "asset.activation", "asset.disclosure"})
        self.assertTrue(control_kinds().issubset(codec_kinds()))
        self.assertEqual(control_operation("asset.disclosure"), "assets.disclosure")
        self.assertTrue(registry["asset.disclosure"]["message_id_required"])
        self.assertFalse(registry["asset.choice"]["message_id_required"])
        for role in ("based_on", "disclosure_offer", "package"):
            definition = model["relations"]["asset.disclosure." + role]
            self.assertEqual((definition["minimum"], definition["maximum"]), (1, 1))
        for field in model["policies"]["disclosure-control-v1"]["budget_consumers"]:
            self.assertGreater(getattr(LIMITS, field), 0)
        self.assertEqual(library_slot("d", {"offer_ref": "a" * 64}), "d." + "a" * 64)
        with self.assertRaises(FairyError):
            library_slot("d", {"package_ref": "a" * 64})

    def test_exact_typed_roots_do_not_scan_original_text(self) -> None:
        record, edges, context, command = fixture()
        references, blobs = disclosure_roots(record, edges, context)
        self.assertEqual(references, [PACKAGE])
        self.assertEqual(blobs, {digest(canonical(command)), command["offer_ref"], "e" * 64})
        self.assertNotIn("f" * 64, blobs)
        self.assertEqual(control_command("assets.disclosure", command), command)

    def test_original_command_is_closed_and_requires_explicit_identity(self) -> None:
        _record, _edges, _context, command = fixture()
        for field in command:
            candidate = copy.deepcopy(command)
            del candidate[field]
            with self.subTest(missing=field), self.assertRaises(FairyError):
                control_command("assets.disclosure", candidate)
        for field, value in [
            ("extra", True),
            ("offer_ref", "legacy"),
            ("decision", "enable"),
            ("privacy", "safe"),
            ("message_id", "unstable identity"),
            ("expected_control", {"local": "prior"}),
            ("text", ""),
        ]:
            with self.subTest(field=field), self.assertRaises(FairyError):
                control_command("assets.disclosure", {**command, field: value})

    def test_offer_is_closed_and_validates_each_typed_path(self) -> None:
        record, _edges, context, _command = fixture()
        offer = json.loads(context.read(record["value"]["offer_ref"]))
        validate("DisclosureOffer", offer)
        for field, value in [
            ("extra", True),
            ("format", True),
            ("store", "wrong"),
            ("model", "wrong"),
            ("nonce", "wrong"),
            ("bundle_ref", "wrong"),
            ("package", {"local": "package"}),
            ("purpose", ""),
        ]:
            with self.subTest(field=field), self.assertRaises(FairyError):
                validate("DisclosureOffer", {**offer, field: value})

    def test_structural_binding_rejects_wrong_owner_roles_content_and_head(self) -> None:
        for defect in (
            "owner",
            "package_owner",
            "package_kind",
            "role",
            "anchor",
            "source",
            "command_size",
            "command_hash",
            "value",
            "head",
            "basis",
            "expected",
        ):
            record, edges, context, _command = fixture()
            if defect == "owner":
                record["owner"] = {"type": "library", "scope": "team"}
            elif defect.startswith("package_"):
                context.resolve(PACKAGE)["owner" if defect == "package_owner" else "kind"] = (
                    {"type": "library", "scope": "team"} if defect == "package_owner" else "content"
                )
            elif defect == "role":
                edges.pop()
            elif defect in {"anchor", "source"}:
                edges[0][defect] = PACKAGE
            elif defect.startswith("command_"):
                source = context.resolve(next(e["target"] for e in edges if e["kind"].endswith("based_on")))
                source["value"]["bytes" if defect == "command_size" else "ref"] = (
                    0 if defect == "command_size" else "f" * 64
                )
                if defect == "command_hash":
                    context = replace(context, read=lambda _ref: b"{}")
            elif defect == "value":
                record["value"]["privacy"] = "restricted"
            else:
                body = context.commit_at(record["ref"]["commit"]).value()
                head = body["heads"][0]
                if defect == "head":
                    head["slot"] = "d." + "f" * 64
                elif defect == "basis":
                    head["basis"] = []
                else:
                    head["expected"] = PACKAGE
                context = replace(context, commit_at=lambda _ref, body=body: Commit(canonical(body)))
            with self.subTest(defect=defect), self.assertRaises(FairyError):
                disclosure_roots(record, edges, context)

    def test_public_disclosure_adapter_requires_trusted_host(self) -> None:
        _record, _edges, _context, command = fixture()
        with self.assertRaises(FairyError) as caught:
            Library.__new__(Library).control("assets.disclosure", command)
        self.assertEqual(caught.exception.code, "not_ready")

    def test_same_owner_message_collision_crosses_control_kinds_before_effect_checks(self) -> None:
        _record, _edges, _context, disclosure = fixture()
        command = {
            "op": "assets.choice",
            "target": {"scope": "personal", "name": "example"},
            "decision": "enable",
            "text": "Enable this family",
            "expected_control": None,
            "message_id": disclosure["message_id"],
        }
        history, view, store = Mock(), Mock(), Mock()
        history.records.return_value = [{"owner": OWNER, "kind": "asset.disclosure", "ref": PACKAGE}]
        view.source_command.return_value = disclosure
        view.control.side_effect = AssertionError("Current effect checks ran before message identity checks")
        store.commit.side_effect = lambda build, **_kwargs: build(history)
        library = Library(store)
        with patch.object(library, "view", return_value=view), self.assertRaises(FairyError) as caught:
            library.control("assets.choice", command)
        self.assertEqual(caught.exception.code, "conflict")
        view.control.assert_not_called()

    def test_message_registry_does_not_expand_selection_to_disclosure(self) -> None:
        class History:
            @staticmethod
            def record(_ref: dict[str, Any]) -> dict[str, Any]:
                return {"kind": "asset.disclosure", "value": {"decision": "allow"}}

        view = LibraryView.__new__(LibraryView)
        view.history = History()
        view._heads = {"personal": {"d." + "a" * 64: PACKAGE}}
        view._scope = None
        view.packages = {}
        self.assertEqual(view.selection_records(), [])


class DisclosureMechanismTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.home = self.root / "home"
        self.workshop = Workshop(self.home)
        self.addCleanup(self.workshop.store.close)
        self.owner = Owner("library", "personal")
        self.package = self.workshop.library.propose(
            {
                "name": "share-example",
                "scope": "personal",
                "kind": "guide",
                "summary": "An explicit synthetic example",
                "tags": [],
                "content": "Synthetic content",
                "evidence": [
                    {"id": "external", "type": "external", "source": "Synthetic source", "note": "Declared"}
                ],
            }
        )
        self.occurrence = self.workshop.library.view().record(self.package)["ref"]
        bundle = {
            "format": 2,
            "source_ref": self.package,
            "ref": self.package,
            "package": self.workshop.library.get(self.package),
        }
        self.bundle = self.workshop.store.put(canonical(bundle))
        self.offer = self.workshop.store.put(
            canonical(
                {
                    "format": 1,
                    "store": self.workshop.store.store_id,
                    "model": model_identity(),
                    "nonce": "e" * 32,
                    "package": self.occurrence,
                    "bundle_ref": self.bundle,
                    "purpose": "Test sharing",
                }
            )
        )

    def command(self, identity: str, *, decision: str = "allow", expected: Any = None) -> dict[str, Any]:
        return {
            "op": "assets.disclosure",
            "offer_ref": self.offer,
            "decision": decision,
            "privacy": "clear" if decision == "allow" else "unknown",
            "text": "Actual synthetic input",
            "message_id": identity,
            "expected_control": expected,
        }

    def admit(
        self, command: dict[str, Any], workshop: Workshop | None = None, *, edit: Any = None
    ) -> dict[str, Any]:
        target = self.workshop if workshop is None else workshop

        def build(history: Any) -> Commit:
            batch = GraphBatch(history, writes=(self.owner,))
            raw = canonical(command)
            source = batch.add(
                self.owner, "input", "content", {"ref": target.store.put(raw), "bytes": len(raw)}
            )
            offer = batch.add(
                self.owner,
                "offer",
                "content",
                {
                    "ref": command["offer_ref"],
                    "bytes": target.store.length(command["offer_ref"]),
                },
            )
            record = batch.add(
                self.owner,
                "decision",
                "asset.disclosure",
                {key: command[key] for key in ("offer_ref", "decision", "privacy", "text")},
            )
            for role, reference in [
                ("based_on", source),
                ("disclosure_offer", offer),
                ("package", self.occurrence),
            ]:
                batch.link(record, role, reference)
            batch.select(
                self.owner,
                library_slot("d", {"offer_ref": self.offer}),
                record,
                basis=[source, offer, self.occurrence],
            )
            if edit is not None:
                edit(batch)
            return batch.seal()

        result = target.store.commit(
            build,
            authority=CommitAuthority(
                frozenset({"capture", "disclose", "choice"}),
                frozenset(),
                frozenset({self.owner}),
            ),
        )
        return result.reference("decision").value()

    def test_real_disclosure_history_root_inventory_restore_and_rebuilt_indices(self) -> None:
        first = self.admit(self.command("first"))
        revoked = self.admit(self.command("revoke", decision="revoke", expected=first))
        history = self.workshop.store.graph()
        blobs, _documents = self.workshop.store.verify_roots(history)
        self.assertTrue({self.offer, self.bundle, digest(canonical(self.command("first")))}.issubset(blobs))
        self.assertEqual(history.semantic_heads(self.owner.value())["d." + self.offer], revoked)
        target = self.root / "backup"
        backup_state(self.home, target)
        verified = verify_backup(target)
        self.assertIsInstance(verified, dict)
        restored = self.root / "restored"
        restore_state(target, restored)
        with Workshop(restored) as recovered:
            self.assertEqual(
                recovered.store.graph().semantic_heads(self.owner.value())["d." + self.offer], revoked
            )
            self.assertEqual(recovered.store.get(self.bundle), self.workshop.store.get(self.bundle))
            recovered.store.rebuild_indexes()
            self.assertEqual(recovered.store.graph().proof(), history.proof())
            with self.assertRaises(FairyError) as caught:
                recovered.library.export(self.package)
            self.assertEqual(caught.exception.code, "not_ready")

    def test_replay_stale_and_nonclear_allow_cannot_create_new_effect(self) -> None:
        command = self.command("first")
        first = self.admit(command)
        revoked = self.admit(self.command("second", decision="revoke", expected=first))
        before = self.workshop.store.graph().proof()
        for candidate in [
            command,
            self.command("stale"),
            {**self.command("bad-privacy", expected=revoked), "privacy": "unknown"},
        ]:
            with self.subTest(candidate=candidate), self.assertRaises(FairyError):
                self.admit(candidate)
            self.assertEqual(self.workshop.store.graph().proof(), before)
        with self.assertRaises(FairyError):
            self.admit(self.command("first", expected=revoked))
        self.assertEqual(
            self.workshop.store.graph().semantic_heads(self.owner.value())["d." + self.offer], revoked
        )

    def test_repointing_a_head_cannot_resurrect_a_prior_allow(self) -> None:
        allowed = self.admit(self.command("allow"))
        revoked = self.admit(self.command("revoke", decision="revoke", expected=allowed))

        def repoint(history: Any) -> Commit:
            batch = GraphBatch(history, writes=(self.owner,))
            batch.select(self.owner, library_slot("d", {"offer_ref": self.offer}), allowed, basis=[allowed])
            return batch.seal()

        with self.assertRaises(FairyError):
            self.workshop.store.commit(
                repoint,
                authority=CommitAuthority(
                    frozenset({"disclose"}),
                    frozenset(),
                    frozenset({self.owner}),
                ),
            )
        self.assertEqual(
            self.workshop.store.graph().semantic_heads(self.owner.value())["d." + self.offer], revoked
        )

    def test_real_cross_kind_collision_and_exact_old_control_replay(self) -> None:
        choice = {
            "target": {"scope": "personal", "name": "share-example"},
            "decision": "disable",
            "text": "Disable family",
            "message_id": "collision",
            "expected_control": None,
        }
        original = self.workshop.library.control("assets.choice", choice)
        replay = self.workshop.library.control("assets.choice", choice)
        self.assertTrue(replay["duplicate"])
        self.assertEqual(replay["record"], original["record"])
        with self.assertRaises(FairyError):
            self.admit(self.command("collision"))
        self.admit(self.command("disclosure"))
        with self.assertRaises(FairyError) as caught:
            self.workshop.library.control("assets.choice", {**choice, "message_id": "disclosure"})
        self.assertEqual(caught.exception.code, "conflict")

    def test_same_batch_cross_kind_original_message_collision_rolls_back(self) -> None:
        command = self.command("same-batch")

        def add_choice(batch: GraphBatch) -> None:
            choice = control_command(
                "assets.choice",
                {
                    "target": {"scope": "personal", "name": "share-example"},
                    "decision": "enable",
                    "text": "Same input identity",
                    "message_id": command["message_id"],
                    "expected_control": None,
                },
            )
            raw = canonical(choice)
            source = batch.add(
                self.owner,
                "second-input",
                "content",
                {
                    "ref": self.workshop.store.put(raw),
                    "bytes": len(raw),
                },
            )
            control = batch.add(
                self.owner,
                "second-control",
                "asset.choice",
                {key: choice[key] for key in ("target", "decision", "text")},
            )
            batch.link(control, "based_on", source)
            batch.select(self.owner, library_slot("c.f", choice["target"]), control, basis=[source])

        before = self.workshop.store.graph().proof()
        with self.assertRaises(FairyError):
            self.admit(command, edit=add_choice)
        self.assertEqual(self.workshop.store.graph().proof(), before)

    def test_two_connections_compare_the_same_offer_precondition(self) -> None:
        barrier = Barrier(2)

        def contend(identity: str) -> str:
            with Workshop(self.home) as workshop:
                barrier.wait(timeout=30)
                try:
                    self.admit(self.command(identity), workshop)
                except FairyError:
                    return "rejected"
                return "committed"

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(contend, ["a", "b"]))
        self.assertCountEqual(outcomes, ["committed", "rejected"])
        self.workshop.store.graph()

    def test_missing_bundle_and_missing_index_are_not_an_absent_permission(self) -> None:
        first = self.admit(self.command("first"))
        self.workshop.store.connection.execute("DELETE FROM graph_heads WHERE slot = ?", ("d." + self.offer,))
        with self.assertRaises(FairyError):
            self.workshop.store.graph()
        self.workshop.store.rebuild_indexes()
        self.assertEqual(
            self.workshop.store.graph().semantic_heads(self.owner.value())["d." + self.offer], first
        )
        self.workshop.store.connection.execute("DELETE FROM blobs WHERE ref = ?", (self.bundle,))
        with self.assertRaises(FairyError):
            self.workshop.store.graph()
        with self.assertRaises(FairyError):
            backup_state(self.home, self.root / "damaged-backup")

    def test_fixed_task_grant_cannot_read_disclosure_or_its_input(self) -> None:
        task = self.workshop.start("A synthetic task")
        decision = self.admit(self.command("private-input"))
        with GraphRead.open(self.home, task=task) as reader:
            for reference in [decision, {**decision, "key": "input"}, {**decision, "key": "offer"}]:
                with self.subTest(reference=reference), self.assertRaises(FairyError) as caught:
                    reader.resolve(reference)
                self.assertEqual(caught.exception.code, "not_found")
            with self.assertRaises(FairyError):
                reader.library_view()

    def test_backup_inventory_cannot_omit_the_nested_bundle_root(self) -> None:
        self.admit(self.command("backup"))
        target = self.root / "backup"
        backup_state(self.home, target)
        manifest_file = target / "manifest.json"
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        self.assertIn(self.bundle, manifest["content"]["blobs"])
        manifest["content"]["blobs"].remove(self.bundle)
        manifest_file.write_bytes(canonical(manifest))
        with self.assertRaises(FairyError):
            verify_backup(target)
        with self.assertRaises(FairyError):
            restore_state(target, self.root / "missing-root-restore")

    def test_distinct_source_readers_do_not_reset_shared_bytes_or_deadline(self) -> None:
        package = self.workshop.library.get(self.package)
        team = self.workshop.library.propose(
            {
                key: value
                for key, value in {**package, "scope": "team", "name": "team-example"}.items()
                if key not in {"format", "version", "base"}
            }
        )
        with (
            _read_operation() as (budget, _deadline),
            GraphRead.open_library(self.home, scope="personal") as reader,
        ):
            reader.library_view()
            first_bytes = budget.snapshot()["read_commit_bytes"]
        bounded_limits = replace(
            LIMITS,
            read_commit_bytes=int(first_bytes) + len(canonical(self.workshop.library.get(team))) - 1,
        )
        with patch("astrofairy._graph.Budget", side_effect=lambda: Budget(bounded_limits)), _read_operation():
            with GraphRead.open_library(self.home, scope="personal") as reader:
                reader.library_view()
            with (
                GraphRead.open_library(self.home, scope="team") as reader,
                self.assertRaises(FairyError) as caught,
            ):
                reader.library_view()
            self.assertEqual(caught.exception.code, "read_budget")
        with _read_operation() as (_budget, deadline), GraphRead.open_library(self.home) as reader:
            with (
                patch("astrofairy._graph.time.monotonic", return_value=deadline + 1),
                self.assertRaises(FairyError) as caught,
            ):
                reader.library_view()
            self.assertEqual(caught.exception.code, "deadline")

    def test_public_control_preflight_and_commit_share_one_cumulative_budget(self) -> None:
        command = {
            "target": {"scope": "personal", "name": "share-example"},
            "decision": "disable",
            "text": "One complete operation",
            "message_id": "bounded-control",
            "expected_control": None,
        }
        before = self.workshop.store.graph().proof()
        created: list[Budget] = []

        def fresh_budget() -> Budget:
            budget = Budget(replace(LIMITS, read_records_and_relations=336))
            created.append(budget)
            return budget

        with (
            patch("astrofairy._graph.Budget", side_effect=fresh_budget),
            self.assertRaises(FairyError) as caught,
        ):
            self.workshop.library.control("assets.choice", command)
        self.assertEqual(caught.exception.code, "limit")
        self.assertTrue(any(budget.exhausted for budget in created))
        self.assertEqual(self.workshop.store.graph().proof(), before)

    def test_public_control_uses_one_read_budget_without_a_caller_wrapper(self) -> None:
        created: list[Budget] = []

        def fresh_budget() -> Budget:
            budget = Budget()
            created.append(budget)
            return budget

        with patch("astrofairy._graph.Budget", side_effect=fresh_budget):
            result = self.workshop.library.control(
                "assets.choice",
                {
                    "target": {"scope": "personal", "name": "share-example"},
                    "decision": "disable",
                    "text": "One scope",
                    "message_id": "one-scope",
                    "expected_control": None,
                },
            )
        self.assertFalse(result["duplicate"])
        active = [budget for budget in created if budget.snapshot().get("read_records_and_relations", 0)]
        self.assertEqual(len(active), 1)

    def test_public_get_borrows_the_active_budget_before_payload_allocation(self) -> None:
        budget = Budget(replace(LIMITS, read_commit_bytes=1))
        with (
            patch("astrofairy._graph.Budget", return_value=budget),
            _read_operation(),
            self.assertRaises(FairyError) as caught,
        ):
            self.workshop.store.get(self.package)
        self.assertEqual(caught.exception.code, "limit")
        self.assertTrue(budget.exhausted)
        self.assertIsInstance(self.workshop.store.get(self.package), bytes)

    def test_management_blob_and_archive_audit_share_budget_and_deadline(self) -> None:
        freeze(self.home, {"value": "Synthetic archive"}, task="a" * 32)
        seen: list[tuple[Any, Any]] = []
        real_hash = Store.hash_ref

        def track(store: Store, ref: str, *, deadline: Any = None, budget: Any = None) -> str:
            seen.append((budget, deadline))
            return real_hash(store, ref, deadline=deadline, budget=budget)

        with (
            patch.object(Store, "hash_ref", track),
            patch("astrofairy._maintenance.audit_archive", wraps=audit_archive) as audit,
        ):
            counts = audit_state(self.home)
        self.assertGreater(counts["document_nodes"], 0)
        self.assertTrue(seen)
        borrowed = audit.call_args.kwargs
        self.assertIsNotNone(borrowed["deadline"])
        self.assertTrue(
            all(
                budget is borrowed["budget"] and deadline == borrowed["deadline"] for budget, deadline in seen
            )
        )
        with self.assertRaises(FairyError) as caught:
            audit_archive(self.home, budget=Budget(), deadline=0)
        self.assertEqual(caught.exception.code, "deadline")

    def test_read_budget_deadline_and_blob_reservation_are_one_operation(self) -> None:
        with _read_operation() as (budget, deadline), _read_operation() as (same, shared_deadline):
            self.assertIs(budget, same)
            self.assertEqual(deadline, shared_deadline)
            with GraphRead.open_library(self.home) as reader:
                self.assertIsInstance(reader.library_view().get(self.package), dict)
                before = budget.snapshot()["read_commit_bytes"]
                reader.library_view()
                self.assertEqual(before, budget.snapshot()["read_commit_bytes"])
            with self.assertRaises(FairyError):
                budget.charge("read_commit_bytes", LIMITS.read_commit_bytes + 1)
            with self.assertRaises(FairyError):
                self.workshop.store.read_blob(self.package, budget=budget, deadline=deadline)
        small = Budget(replace(LIMITS, read_commit_bytes=1))
        with self.assertRaises(FairyError):
            self.workshop.store.read_blob(self.package, budget=small)
        with self.assertRaises(FairyError) as caught:
            self.workshop.store.read_blob(self.package, budget=Budget(), deadline=0)
        self.assertEqual(caught.exception.code, "deadline")


if __name__ == "__main__":
    unittest.main()
