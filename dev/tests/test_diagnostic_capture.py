from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

from dev import diagnose_postrelease as probe


class DiagnosticCaptureTests(unittest.TestCase):
    def test_close_capture_survives_success_failure_timeout_and_launch_error(self) -> None:
        with tempfile.TemporaryDirectory(dir=probe.ROOT / ".test-runs") as temporary:
            root = Path(temporary)
            fixture_root = root / ".evaluation"
            fixture_root.mkdir()
            stdout = b'{"delivery":{"state":"failed"}}\r\n'
            stderr = b"AF_ROOT_PROBE failure\r\n"
            for code in (0, 1, "timeout", "launch_error"):
                with self.subTest(code=code):
                    logs = fixture_root / str(code)
                    arguments = ["python", "-I", "-B", "fairy.py", "--home", "state", "submit", "task"]
                    ci = SimpleNamespace(run=None, main=None, AGENTS=())

                    def process(
                        argv: list[str],
                        code: int | str = code,
                        **kwargs: Any,
                    ) -> subprocess.CompletedProcess[bytes]:
                        if code == "launch_error":
                            raise FileNotFoundError("missing interpreter fixture")
                        kwargs["stdout"].write(stdout)
                        kwargs["stderr"].write(stderr)
                        if code == "timeout":
                            raise subprocess.TimeoutExpired(argv, 120)
                        return subprocess.CompletedProcess(argv, int(code))

                    def main(ci: SimpleNamespace = ci, arguments: list[str] = arguments) -> None:
                        value = ci.run(arguments, root, {}, {"op": "close"})
                        self.assertEqual(value["delivery"]["state"], "failed")

                    ci.main = main
                    args = argparse.Namespace(
                        logs=logs,
                        node="node",
                        skills_cli="skills",
                        python="python",
                        source="fixed-source",
                        out=fixture_root / "installation",
                    )
                    with (
                        patch.object(probe, "ROOT", root),
                        patch.object(probe.importlib, "import_module", return_value=ci),
                        patch.object(probe.subprocess, "run", side_effect=process),
                        patch.object(sys, "argv", []),
                    ):
                        if code == "timeout":
                            with self.assertRaises(subprocess.TimeoutExpired):
                                probe.installation(args)
                        elif code == "launch_error":
                            with self.assertRaises(FileNotFoundError):
                                probe.installation(args)
                        elif code:
                            with self.assertRaises(subprocess.CalledProcessError):
                                probe.installation(args)
                        else:
                            self.assertEqual(probe.installation(args), 0)
                    self.assertEqual(
                        (logs / "close.stdout.txt").read_bytes(), b"" if code == "launch_error" else stdout
                    )
                    self.assertEqual(
                        (logs / "close.stderr.txt").read_bytes(), b"" if code == "launch_error" else stderr
                    )
                    calls = json.loads((logs / "calls.json").read_text(encoding="utf-8"))
                    self.assertEqual(calls[0]["exit_code"], code if isinstance(code, int) else None)
                    self.assertEqual(
                        calls[0]["state"], "completed" if isinstance(code, int) else "incomplete"
                    )

    def test_child_returns_the_product_cli_failure_code(self) -> None:
        with (
            patch.object(probe.importlib, "import_module") as modules,
            patch.object(sys, "path", list(sys.path)),
        ):
            delivery = SimpleNamespace(deliver=lambda *_args: None)
            for name in (
                "_delivery_root",
                "_file_lock",
                "_deliver_locked",
                "_require_plain_directory",
                "_build_staging",
                "_write_bagit_1",
                "_private_tree",
                "_verify",
                "_publish_repair",
            ):
                setattr(delivery, name, lambda *_args: None)
            runtime = SimpleNamespace(deliver_bag=None)
            cli = SimpleNamespace(main=lambda _args: 1)
            modules.side_effect = [delivery, runtime, cli]
            self.assertEqual(probe.child(Path("copied/fairy.py"), "state", "task"), 1)
