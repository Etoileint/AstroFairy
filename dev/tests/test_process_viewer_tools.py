from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from astrofairy._errors import FairyError

from dev.check_process_viewer import _finish


class ProcessViewerToolTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.configuration = {
            "url": "http://127.0.0.1:12345/#token=PRIVATE-CANARY",
            "browser": "unused-private-browser",
            "vendor": "unused-private-vendor",
        }

    def helper(self, value: bytes, out: Path, code: str | None = None) -> subprocess.CompletedProcess[bytes]:
        argv = [sys.executable, "-B", "dev/_process_viewer_browser.py", "--out", str(out)]
        if code is not None:
            argv = [sys.executable, "-B", "-c", code, str(out)]
        return subprocess.run(
            argv, input=value, capture_output=True, env=dict(os.environ), timeout=10, check=False
        )

    def test_browser_exception_with_private_url_has_only_a_safe_failure_projection(self) -> None:
        source = """import runpy,sys,types
package=types.ModuleType('playwright');package.__path__=[]
module=types.ModuleType('playwright.sync_api')
def fail():raise RuntimeError('http://127.0.0.1:12345/#token=PRIVATE-CANARY')
module.sync_playwright=fail
sys.modules['playwright']=package;sys.modules['playwright.sync_api']=module
sys.argv=['dev/_process_viewer_browser.py','--out',sys.argv[1]]
runpy.run_path('dev/_process_viewer_browser.py',run_name='__main__')
"""
        result = self.helper(json.dumps(self.configuration).encode(), self.root / "failure", source)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["exception_type"], "RuntimeError")
        self.assertEqual(result.stderr, b"")
        self.assertTrue(
            b"PRIVATE-CANARY" not in result.stdout + result.stderr,
            "The private exception message escaped its projection",
        )

    def test_unknown_configuration_is_rejected_before_browser_import_or_output_creation(self) -> None:
        out = self.root / "unused"
        result = self.helper(json.dumps(dict(self.configuration, principal="untrusted")).encode(), out)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["exception_type"], "ValueError")
        self.assertFalse(out.exists())
        self.assertTrue(b"PRIVATE-CANARY" not in result.stdout + result.stderr)

    def test_existing_output_is_preserved_on_refusal(self) -> None:
        out = self.root / "existing"
        out.mkdir()
        sentinel = out / "result.json"
        sentinel.write_bytes(b"existing evidence")
        result = self.helper(json.dumps(self.configuration).encode(), out)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(sentinel.read_bytes(), b"existing evidence")
        self.assertEqual(json.loads(result.stdout)["exception_type"], "FileExistsError")

    def test_lost_ack_and_observed_child_exit_are_separate_results(self) -> None:
        class Child:
            def wait(self, *, timeout: float) -> int:
                self.timeout = timeout
                return 0

        with patch(
            "astrofairy._viewer_runtime._control", side_effect=FairyError("view_unavailable", "Lost ack")
        ):
            result = _finish({}, Child())
        self.assertEqual(result["acknowledgement"], "unknown; no automatic replay")
        self.assertEqual(result["actual_child_exit"], 0)

    def test_unconfirmed_shutdown_never_signals_a_concurrently_reaped_child(self) -> None:
        class Child:
            def wait(self, *, timeout: float) -> int:
                raise subprocess.TimeoutExpired("fixture", timeout)

            def kill(self) -> None:
                raise AssertionError("No signal to an unverified target")

        with patch("astrofairy._viewer_runtime._control", return_value={}):
            result = _finish({}, Child())
        self.assertTrue(result["shutdown_unconfirmed"])
        self.assertIsNone(result["actual_child_exit"])
        self.assertFalse(result["signal_sent"])
