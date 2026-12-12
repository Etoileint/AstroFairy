from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from typing import Any

from astrofairy._contracts import (
    COMMANDS,
    PROTOCOL_VERSION,
    RECEIPT_PROJECTION_FORMAT,
    STAGE_PACKET_VERSION,
    canonical,
    command_value,
    parse_json,
)
from astrofairy._errors import FairyError
from astrofairy._graph import (
    LocalRef,
    Owner,
    RecordRef,
    StreamHead,
    model_identity,
    model_manifest,
    parse_commit,
    schema_for,
    validate,
)
from astrofairy._limits import LIMITS, Budget
from astrofairy._runtime import Workshop

TASK = {"type": "task", "id": "a" * 32}
REF = {"store": "b" * 32, "commit": "c" * 64, "key": "record"}


def batch() -> dict[str, Any]:
    return {
        "format": 1,
        "model": model_identity(),
        "store": "b" * 32,
        "nonce": "d" * 32,
        "footprints": [{"owner": dict(TASK), "access": "write", "expected_head": None, "next_seq": 1}],
        "records": [
            {
                "key": "intent",
                "owner": dict(TASK),
                "kind": "intent",
                "format": 1,
                "value": {"key": "step", "intention": "Inspect the original observation"},
            }
        ],
        "relations": [],
        "heads": [],
    }


class ProcessContractTests(unittest.TestCase):
    def test_identity_reserved_bytes_are_shared_and_exhaustion_cannot_be_revived(self) -> None:
        budget = Budget(replace(LIMITS, read_commit_bytes=3))
        budget.charge_once("read_commit_bytes", ("commit", "same-sealed-batch"), 2)
        budget.charge_once("read_commit_bytes", ("commit", "same-sealed-batch"), 2)
        self.assertEqual(budget.snapshot()["read_commit_bytes"], 2)
        with self.assertRaises(FairyError):
            budget.charge("read_commit_bytes", 2)
        for identity in ("same-sealed-batch", "new-sealed-batch"):
            with self.subTest(identity=identity), self.assertRaises(FairyError):
                budget.charge_once("read_commit_bytes", ("commit", identity), 0)

    def test_new_protocol_has_one_closed_definition_source(self) -> None:
        self.assertEqual((PROTOCOL_VERSION, STAGE_PACKET_VERSION, RECEIPT_PROJECTION_FORMAT), (13, 3, 3))
        model = model_manifest()
        self.assertEqual(set(model), {"format", "kinds", "relations", "heads", "commands", "policies"})
        self.assertEqual(len(model["kinds"]["records"]), 27)
        self.assertEqual(set(COMMANDS), set(model["commands"]))
        identity = model_identity()
        model["kinds"]["records"].clear()
        self.assertEqual(model_identity(), identity)
        self.assertEqual(len(model_manifest()["kinds"]["records"]), 27)
        self.assertEqual(
            set(schema_for("Record")["properties"]["kind"]["enum"]), set(model_manifest()["kinds"]["records"])
        )

    def test_typed_references_and_owners_are_immutable_and_validated(self) -> None:
        self.assertEqual(Owner.parse(TASK).value(), TASK)
        self.assertEqual(Owner.parse({"type": "library", "scope": "team"}).key, "team")
        self.assertEqual(RecordRef.parse(REF).value(), REF)
        self.assertEqual(LocalRef("born").value(), {"local": "born"})
        self.assertEqual(StreamHead("c" * 64, 1).seq, 1)
        with self.assertRaises(FrozenInstanceError):
            LocalRef("born").local = "other"
        for structure, value in [
            ("Owner", {**TASK, "scope": "team"}),
            ("Owner", {"type": "library", "scope": "home"}),
            ("RecordRef", {"local": "born"}),
            ("RecordRef", {**REF, "seq": 2}),
            ("RecordRef", {**REF, "commit": "old-event-id"}),
            ("RecordRef", {**REF, "commit": "c" * 64 + "\n"}),
            ("Owner", {**TASK, "id": "a" * 32 + "\n"}),
            ("LocalRef", {**REF, "local": "born"}),
            ("StreamHead", {"commit": "c" * 64, "seq": True}),
            ("StreamHead", {"commit": "c" * 64, "seq": 1.0}),
        ]:
            with self.subTest(structure=structure, value=value), self.assertRaises(FairyError):
                validate(structure, value)
        with self.assertRaises(FairyError):
            StreamHead("c" * 64, seq=True)

    def test_sealing_is_canonical_and_returns_independent_values(self) -> None:
        original = batch()
        second = copy.deepcopy(original["records"][0])
        second["key"] = "another"
        original["records"].append(second)
        sealed = parse_commit(original)
        reordered = copy.deepcopy(original)
        reordered["records"].reverse()
        self.assertEqual(sealed.digest, parse_commit(reordered).digest)
        original["records"].clear()
        exposed = sealed.value()
        exposed["records"].clear()
        self.assertEqual(len(sealed.value()["records"]), 2)
        self.assertEqual(sealed.reference("intent").commit, sealed.digest)
        with self.assertRaises(FairyError):
            sealed.reference("missing")

    def test_commit_rejects_wrong_formats_model_unknown_fields_and_duplicate_keys(self) -> None:
        for field, value in [
            ("format", True),
            ("format", 1.0),
            ("format", 0),
            ("model", "e" * 64),
            ("unknown", 0),
        ]:
            candidate = batch()
            candidate[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(FairyError):
                parse_commit(candidate)
        candidate = batch()
        candidate["records"].append(copy.deepcopy(candidate["records"][0]))
        with self.assertRaises(FairyError):
            parse_commit(candidate)
        for raw in [b'{"format":1,"format":1}', b"\xff", b'{"value":NaN}', b'{"value":Infinity}']:
            with self.subTest(raw=raw), self.assertRaises(FairyError):
                parse_commit(raw)
        with self.assertRaises(FairyError):
            canonical({"bad": "\ud800"})
        with self.assertRaises(FairyError):
            parse_json('{"a":{"k":1,"k":2}}')

    def test_write_footprint_and_closed_record_value_are_required(self) -> None:
        for operation in (
            "duplicate_owner",
            "read_writer",
            "wrong_sequence",
            "unknown_kind",
            "extra_value",
            "wrong_owner",
        ):
            candidate = batch()
            if operation == "duplicate_owner":
                candidate["footprints"].append(copy.deepcopy(candidate["footprints"][0]))
            elif operation == "read_writer":
                candidate["footprints"][0] = {"owner": TASK, "access": "read", "expected_head": None}
            elif operation == "wrong_sequence":
                candidate["footprints"][0]["next_seq"] = 2
            elif operation == "unknown_kind":
                candidate["records"][0]["kind"] = "step.completed"
            elif operation == "extra_value":
                candidate["records"][0]["value"]["status"] = "done"
            else:
                candidate["records"][0]["owner"] = {"type": "library", "scope": "team"}
            with self.subTest(operation=operation), self.assertRaises(FairyError):
                parse_commit(candidate)

    def test_local_relation_requires_new_anchor_correct_endpoints_and_registered_role(self) -> None:
        candidate = batch()
        candidate["records"][0]["kind"] = "content"
        candidate["records"][0]["value"] = {"ref": "f" * 64, "bytes": 0}
        candidate["records"].append(
            {
                "key": "output",
                "owner": dict(TASK),
                "kind": "output",
                "format": 1,
                "value": {"path": "result.txt", "ref": "f" * 64, "bytes": 0, "media_type": "text/plain"},
            }
        )
        candidate["relations"] = [
            {
                "key": "content-link",
                "format": 1,
                "kind": "output.content",
                "anchor": {"local": "output"},
                "source": {"local": "output"},
                "target": {"local": "intent"},
                "value": {},
            }
        ]
        parse_commit(candidate)
        for field, value in [
            ("anchor", REF),
            ("target", {"local": "missing"}),
            ("kind", "unknown.role"),
            ("value", {"extra": 1}),
        ]:
            wrong = copy.deepcopy(candidate)
            wrong["relations"][0][field] = value
            with self.subTest(field=field), self.assertRaises(FairyError):
                parse_commit(wrong)
        candidate["relations"][0]["target"] = {**REF, "store": "e" * 32}
        with self.assertRaises(FairyError):
            parse_commit(candidate)

    def test_head_slots_are_registered_unique_and_typed(self) -> None:
        candidate = batch()
        candidate["heads"] = [
            {"owner": TASK, "slot": "task.plan", "expected": None, "next": {"local": "intent"}, "basis": []}
        ]
        for slot in ("task.plan", "task.unknown"):
            candidate["heads"][0]["slot"] = slot
            with self.subTest(slot=slot), self.assertRaises(FairyError):
                parse_commit(candidate)

    def test_review_revision_starts_at_one(self) -> None:
        record = {
            "key": "review",
            "owner": TASK,
            "kind": "review",
            "format": 1,
            "value": {
                "verdict": "pass",
                "revision": 1,
                "basis": "Grounded synthetic value",
                "checker": {"producer": "model", "capability": None, "contract_ref": None},
                "target_value": {"scope": "content", "ref": "e" * 64},
                "criterion_fingerprint": "f" * 64,
                "snapshot": "d" * 64,
            },
        }
        validate("Record", record)
        for value in (0, -1, True, 1.0):
            record["value"]["revision"] = value
            with self.subTest(revision=value), self.assertRaises(FairyError):
                validate("Record", record)

    def test_original_member_delivery_values_and_head_union_remain_representable(self) -> None:
        from astrofairy._contracts import delivery_plan_value, member_value  # noqa: PLC0415

        member = member_value(
            {"ref": "f" * 64, "path": "result.txt", "bytes": 2, "media_type": "text/plain", "role": "answer"}
        )
        validate("Member", member)
        record = {"key": "member", "owner": TASK, "kind": "member", "format": 1, "value": member}
        validate("Record", record)
        validate("DeliveryPlan", delivery_plan_value({"members": [{"path": "result.txt", "role": "answer"}]}))
        candidate = batch()
        candidate["records"] = [
            {
                "key": "input",
                "owner": TASK,
                "kind": "input",
                "format": 1,
                "value": {
                    "message_id": "message",
                    "kind": "context",
                    "text": "Additional context",
                    "action": None,
                    "scope": None,
                    "canonical_input_ref": "f" * 64,
                },
            }
        ]
        candidate["heads"] = [
            {
                "owner": TASK,
                "slot": "task.confirmation_policy",
                "expected": None,
                "next": {"local": "input"},
                "basis": [],
            },
            {"owner": TASK, "slot": "task.pending_question", "expected": None, "next": None, "basis": []},
        ]
        parse_commit(candidate)
        candidate["heads"].append(copy.deepcopy(candidate["heads"][0]))
        with self.assertRaises(FairyError):
            parse_commit(candidate)

    def test_commands_reject_obsolete_fields_bool_counters_and_untyped_refs(self) -> None:
        valid = {"op": "answer", "kind": "context", "message_id": "message", "text": "New context"}
        self.assertEqual(command_value(valid), valid)
        for extra in [
            {"expected_seq": True},
            {"reply_to": "old-question"},
            {"event": "old"},
            {"kind": "decision"},
        ]:
            with self.subTest(extra=extra), self.assertRaises(FairyError):
                command_value({**valid, **extra})

    def test_query_is_closed_bounded_and_uses_only_typed_refs(self) -> None:
        validate("Query", {"kind": "record", "ref": REF})
        validate("Query", {"kind": "neighborhood", "roots": [REF], "roles": [], "depth": 0})
        for value in [
            {},
            {"kind": "whole-home"},
            {"kind": "record", "ref": "old-event"},
            {"kind": "issues", "assessment": True},
            {"kind": "neighborhood", "roots": [REF], "depth": LIMITS.query_depth_max + 1},
            {"kind": "neighborhood", "roots": [REF], "roles": ["unknown.role"]},
            {"kind": "neighborhood", "roots": [REF], "node_limit": LIMITS.node_page_max + 1},
        ]:
            with self.subTest(value=value), self.assertRaises(FairyError):
                validate("Query", value)

    def test_local_birth_or_truncated_projection_cannot_claim_complete_history(self) -> None:
        coverage = {
            "status": "partial",
            "scope": "authorized-projection",
            "history": "birth-only",
            "node_set_complete": True,
            "relation_set_complete": True,
            "external_references": True,
            "boundaries": [],
            "returned_nodes": 1,
            "returned_relations": 0,
            "next_cursor": None,
        }
        validate("Coverage", coverage)
        with self.assertRaises(FairyError):
            validate("Coverage", {**coverage, "status": "complete"})
        complete = {**coverage, "status": "complete", "history": "full-required"}
        validate("Coverage", complete)
        for change in [
            {"boundaries": ["node-page"]},
            {"next_cursor": "next"},
            {"node_set_complete": False},
            {"scope": "global"},
        ]:
            with self.subTest(change=change), self.assertRaises(FairyError):
                validate("Coverage", {**complete, **change})

    def test_current_assessment_cannot_be_injected_into_historical_frame(self) -> None:
        identity = model_identity()
        frame = {
            "format": 1,
            "cut": {"format": 1, "store": "b" * 32, "model": identity, "heads": [], "proof": "c" * 64},
            "nodes": [],
            "relations": [],
            "coverage": {
                "status": "complete",
                "scope": "authorized-projection",
                "history": "full-required",
                "node_set_complete": True,
                "relation_set_complete": True,
                "external_references": False,
                "boundaries": [],
                "returned_nodes": 0,
                "returned_relations": 0,
                "next_cursor": None,
            },
            "integrity": {
                "status": "verified",
                "model": identity,
                "cut_proof": "c" * 64,
                "verification": "full-required-history",
                "reasons": [],
            },
        }
        validate("ProcessFrame", frame)
        with self.assertRaises(FairyError):
            validate("ProcessFrame", {**frame, "assessment": {}})
        validate(
            "ReadError",
            {
                "format": 1,
                "error": {
                    "code": "source_unavailable",
                    "message": "Source is unavailable",
                    "retryable": True,
                },
                "coverage": None,
            },
        )

    def test_assessment_and_export_observation_require_real_utc_times(self) -> None:
        cut = {"format": 1, "store": "b" * 32, "model": "c" * 64, "heads": [], "proof": "d" * 64}
        body = {
            "format": 1,
            "cut": cut,
            "identity": "e" * 64,
            "observed_at": "2026-12-09T02:00:00Z",
            "inputs": {
                "model": "c" * 64,
                "checker_registry": None,
                "library_cut": None,
                "external_observation": None,
            },
            "coverage": {
                "status": "partial",
                "scope": "authorized-projection",
                "history": "unverified",
                "node_set_complete": False,
                "relation_set_complete": False,
                "external_references": False,
                "boundaries": ["source-missing"],
                "returned_nodes": 0,
                "returned_relations": 0,
                "next_cursor": None,
            },
            "checks": [],
            "export_observations": [
                {
                    "identity": "f" * 64,
                    "occurred_at": "2026-12-09T02:00:00.123+00:00",
                    "depth": "metadata",
                    "state": "unknown",
                    "document": None,
                }
            ],
        }
        validate("Assessment", body)
        for field in ("observed_at", "occurred_at"):
            for timestamp in (
                "not-a-time",
                "2026-12-09T02:00:00",
                "2026-12-09T02:00:00+01:00",
                "2026-02-30T02:00:00Z",
            ):
                candidate = copy.deepcopy(body)
                if field == "observed_at":
                    candidate[field] = timestamp
                else:
                    candidate["export_observations"][0][field] = timestamp
                with self.subTest(field=field, timestamp=timestamp), self.assertRaises(FairyError):
                    validate("Assessment", candidate)

    def test_every_numeric_budget_has_unit_consumer_and_independent_excess_rejection(self) -> None:
        for declaration in LIMITS.manifest():
            if declaration["budget"][0] not in {"G", "V", "H", "T"} or declaration["unit"] == "literal":
                continue
            with self.subTest(field=declaration["field"]):
                self.assertTrue(declaration["consumer"])
                self.assertTrue(declaration["unit"])
                counter = Budget()
                counter.measure(declaration["field"], declaration["value"])
                with self.assertRaises(FairyError):
                    counter.measure(declaration["field"], declaration["value"] + 1)
                self.assertTrue(counter.exhausted)
                with self.assertRaises(FairyError):
                    counter.measure(declaration["field"], 0)
        for value in (True, -1, float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(FairyError):
                Budget().measure("commit_records", value)

    def test_workshop_initializes_only_the_new_graph_store(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory) / "new-home"
            with Workshop(home) as workshop:
                task = workshop.start("Synthetic current task")
                self.assertIsNone(workshop.state(task).plan)
                self.assertFalse(workshop.state(task).work_ready())
                tables = {
                    row[0]
                    for row in workshop.store.connection.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                }
                self.assertIn("graph_commits", tables)
                self.assertFalse(tables.intersection({"events", "assets", "asset_events"}))

    def test_public_cli_schema_diagnostic_and_start_never_create_an_old_store(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            for operation in ("schema", "doctor", "start"):
                home = Path(directory) / operation
                arguments = (
                    [operation, "--request", "Synthetic current input"]
                    if operation == "start"
                    else [operation]
                )
                process = subprocess.run(
                    [sys.executable, "-B", "-m", "astrofairy", "--home", str(home), *arguments],
                    capture_output=True,
                    check=False,
                    timeout=30,
                )
                result = json.loads(process.stdout)
                with self.subTest(operation=operation):
                    self.assertLessEqual(len(process.stdout), LIMITS.response_bytes)
                    self.assertNotIn("error", result)
                    if operation == "doctor":
                        self.assertEqual(process.returncode, 0 if result["ready"] else 1)
                        self.assertFalse(home.exists())
                    elif operation == "schema":
                        self.assertEqual(process.returncode, 0)
                        self.assertEqual(result["protocol_version"], 13)
                        self.assertFalse(home.exists())
                    else:
                        self.assertEqual(process.returncode, 0)
                        self.assertEqual(result["action"], "refine")
                        with Workshop(home) as workshop:
                            self.assertEqual(workshop.state(result["task"]).seq, 1)


if __name__ == "__main__":
    unittest.main()
