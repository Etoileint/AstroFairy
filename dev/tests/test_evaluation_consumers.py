from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from astrofairy import Workshop

from dev.evaluate_learning import _complete
from dev.evaluate_retrieval import FIXTURE, _adopt, _baseline
from dev.measure_resources import _capture


class EvaluationConsumerTests(unittest.TestCase):
    def test_current_task_and_typed_library_baseline_without_model_inference(self) -> None:
        with tempfile.TemporaryDirectory() as temporary, Workshop(Path(temporary) / "state") as workshop:
            task, output, read = _complete(workshop, "Deliver a checked fixture", "Controlled result")
            self.assertEqual(workshop.state(task).outcome, "complete")
            self.assertEqual(output["path"], "result.md")
            self.assertIsNone(read)
            asset = json.loads(FIXTURE.read_text(encoding="utf-8"))["assets"][0]
            ref = _adopt(workshop, asset, metadata_only=False)
            self.assertEqual(workshop.library.status(ref), "stable")
            self.assertIn(asset["name"], _baseline(workshop.store, "", None, None))
            workshop.library.retire(ref)
            self.assertEqual(_baseline(workshop.store, "", None, None), [])

    def test_resource_capture_uses_current_plan_confirmation_and_context(self) -> None:
        with (
            tempfile.TemporaryDirectory() as temporary,
            patch.dict(os.environ, {"FAIRY_MEASURE_BYTES": "1024"}),
        ):
            result = _capture(Path(temporary))
            self.assertEqual(result["captured_bytes"], 1024)
            if sys.platform == "win32":
                self.assertIsNone(result["peak_rss_kb"])
            else:
                self.assertGreater(result["peak_rss_kb"], 0)
