from __future__ import annotations

import base64
import hashlib
import json
import unittest
from pathlib import Path
from typing import Any

from astrofairy._capabilities import Capability, builtins
from astrofairy._contracts import RECEIPT_PROJECTION_FORMAT, canonical
from astrofairy._delivery import _receipt
from astrofairy._graph import GraphHistory
from astrofairy._kernel import TaskView
from astrofairy._task_presentation import TaskPresentation

FIXTURE = Path(__file__).parent / "fixtures/receipt-projection-3-v4.json"


class ReceiptGoldenTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(self.fixture["format"], 1)
        self.history = GraphHistory(
            self.fixture["store"],
            {identity: value.encode("utf-8") for identity, value in self.fixture["commits"].items()},
        )
        self.content = {
            identity: base64.b64decode(raw, validate=True)
            for identity, raw in self.fixture["content"].items()
        }
        for identity, value in self.content.items():
            self.assertEqual(hashlib.sha256(value).hexdigest(), identity)

    def view(self) -> TaskView:
        return TaskView.from_history(self.history, self.fixture["task"], self.content.__getitem__)

    def receipt(self, view: TaskView, capabilities: dict[str, Capability]) -> dict[str, Any]:
        presenter = TaskPresentation(Path(), capabilities)
        return _receipt(view, presenter.inspect(view))

    def test_current_fixture_retains_the_previous_semantic_oracle(self) -> None:
        provenance = self.fixture["identity_rebase_s2"]
        parent_bytes = (FIXTURE.parent / provenance["parent_fixture"]).read_bytes()
        self.assertEqual(hashlib.sha256(parent_bytes).hexdigest(), provenance["parent_sha256"])
        previous = json.loads(parent_bytes)
        commits = {new: old for old, new in provenance["commit_map"].items()}
        blobs = {new: old for old, new in provenance["content_map"].items()}
        self.assertEqual(len(commits), len(previous["commits"]))

        def restore(value: Any) -> Any:
            if isinstance(value, list):
                return [restore(item) for item in value]
            if not isinstance(value, dict):
                return value
            result = {key: restore(item) for key, item in value.items()}
            if set(value) in ({"store", "commit", "key"}, {"commit", "seq"}):
                result["commit"] = commits[value["commit"]]
            if "canonical_input_ref" in value:
                result["canonical_input_ref"] = blobs[value["canonical_input_ref"]]
            return result

        for identity, encoded in self.fixture["commits"].items():
            restored = restore(json.loads(encoded))
            restored["model"] = provenance["parent_model"]
            self.assertEqual(canonical(restored).decode("utf-8"), previous["commits"][commits[identity]])
        self.assertEqual(len(self.fixture["content"]), len(previous["content"]))
        for identity, encoded in self.fixture["content"].items():
            raw = base64.b64decode(encoded, validate=True)
            old = blobs.get(identity, identity)
            if identity in blobs:
                raw = canonical(restore(json.loads(raw)))
            self.assertEqual(raw, base64.b64decode(previous["content"][old], validate=True))
        expected = restore(self.fixture["receipt"]["body"])
        expected["cut"]["model"] = provenance["parent_model"]
        expected["cut"]["proof"] = previous["receipt"]["body"]["cut"]["proof"]
        self.assertEqual(canonical(expected), canonical(previous["receipt"]["body"]))

    def test_frozen_graph_commits_produce_the_committed_receipt_bytes(self) -> None:
        state = self.view()
        self.assertEqual(RECEIPT_PROJECTION_FORMAT, 3)
        self.assertFalse(state.live_checkers)
        self.assertEqual(state.checker_contracts, {})
        self.assertTrue(state.complete())
        self.assertFalse(state.work_ready())
        receipt = self.receipt(state, builtins())
        encoded = canonical(receipt)
        self.assertEqual(encoded, canonical(self.fixture["receipt"]["body"]))
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), self.fixture["receipt"]["canonical_sha256"])

    def test_changed_live_checkers_do_not_change_the_historical_receipt(self) -> None:
        capabilities = builtins()
        shared = capabilities["snapshot.check"]
        capabilities["snapshot.check"] = Capability(
            shared.effect,
            shared.handler,
            admission=shared.admission,
            description="Changed checker definition",
            input_schema=shared.input_schema,
        )
        historical = self.view()
        self.assertTrue(historical.complete())
        rebuilt = self.receipt(historical, capabilities)
        self.assertEqual(canonical(rebuilt), canonical(self.fixture["receipt"]["body"]))
        current = self.view()
        current.live_checkers = True
        current.checker_contracts = {
            name: hashlib.sha256(canonical(capability.definition(name))).hexdigest()
            for name, capability in capabilities.items()
            if name in {"content.check", "snapshot.check"}
        }
        self.assertFalse(current.complete())
        self.assertEqual(canonical(self.receipt(self.view(), capabilities)), canonical(rebuilt))
