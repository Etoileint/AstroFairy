from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from dev import check_installation


class InstallationContractTests(unittest.TestCase):
    def test_installed_copy_uses_record_evidence_and_completes_delivery(self) -> None:
        actual_run = check_installation.run
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            node = root / "controlled-node"

            def run(arguments: list[str], directory: Path, env: dict[str, str], data: Any = None) -> Any:
                if arguments[0] == str(node):
                    installed = directory / ".agents" / "skills" / "fairy"
                    installed.parent.mkdir(parents=True)
                    shutil.copytree(
                        check_installation.ROOT / "skills" / "fairy",
                        installed,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
                    )
                    return {"path": str(installed)}
                try:
                    return actual_run(arguments, directory, env, data)
                except subprocess.CalledProcessError as error:
                    raise AssertionError(error.stdout) from error

            environment = dict(
                os.environ,
                ORT_DISABLE_TELEMETRY="1",
                PYTHONDONTWRITEBYTECODE="1",
                GIT_CONFIG_GLOBAL=os.devnull,
                GIT_CONFIG_NOSYSTEM="1",
            )
            with patch("dev.check_installation.run", side_effect=run):
                result = check_installation.probe(
                    node,
                    root / "controlled-cli.mjs",
                    root / "project",
                    "codex",
                    environment,
                    python=Path(sys.executable).absolute(),
                    source=str(check_installation.ROOT),
                )
            self.assertTrue(result["bag_validation"]["valid"])
            self.assertEqual(result["close"]["outcome"], "complete")
