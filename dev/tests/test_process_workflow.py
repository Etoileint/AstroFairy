from __future__ import annotations

import copy
import hashlib
import json
import shutil
import tempfile
import tomllib
import unittest
from importlib.metadata import version
from pathlib import Path
from typing import Any

from astrofairy._version import __version__

from dev.check_process_assets import ROOT, SOURCES, STATIC
from dev.check_process_assets import check as check_assets
from dev.check_process_plan_evidence import REQUIRED, check


def _write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


class ProcessWorkflowTests(unittest.TestCase):
    def test_installed_project_metadata_matches_source_version(self) -> None:
        self.assertEqual(
            version("astrofairy"), __version__, "Installed project metadata must match the source version"
        )

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.methods = self.root / "authorized-originals"
        self.methods.mkdir()
        self.roles: dict[str, Any] = {"format": 1, "roles": {}}
        for role, ids in REQUIRED.items():
            source_rows = []
            methods = []
            for identity in sorted(ids):
                external = identity + ".md"
                (self.methods / external).write_text("Fixture original " + identity, encoding="utf-8")
                sha = hashlib.sha256((self.methods / external).read_bytes()).hexdigest()
                index = len(source_rows)
                source_rows.append({"identity": identity, "sha256": sha})
                binding = {
                    "path": role + ".json",
                    "pointer": f"/loaded/{index}",
                    "identity_field": "identity",
                    "identity": identity,
                }
                methods.append(
                    {
                        "id": identity,
                        "external_path": external,
                        "sha256": sha,
                        "current": dict(binding),
                        "original": dict(binding),
                        "full_read": {
                            "path": role + ".json",
                            "pointer": "/trajectory",
                            "value": "full read fixture claim",
                        },
                    }
                )
            _write(
                self.root / (role + ".json"),
                {
                    "loaded": source_rows,
                    "trajectory": "full read fixture claim",
                    "available": True,
                    "unit": role,
                },
            )
            self.roles["roles"][role] = {
                "unit": role,
                "unit_binding": {"path": role + ".json", "pointer": "/unit"},
                "methods": methods,
                "supply": {"path": role + ".json", "pointer": "/available"},
            }
        (self.root / "spec.md").write_text(
            "# 1. Contract\nS0.03 declares HTTP bounds.\n## 1.2 Scope\n", encoding="utf-8"
        )
        self.roles["coverage"] = {
            "source_policy": "policy.json",
            "required": [{"output": "O02", "owner": "S0", "step": "S0.03"}],
            "mappings": [
                {
                    "output": "O02",
                    "owner": "S0",
                    "step": "S0.03",
                    "path": "spec.md",
                    "sha256": hashlib.sha256((self.root / "spec.md").read_bytes()).hexdigest(),
                    "line_start": 2,
                    "line_end": 2,
                }
            ],
        }
        self.roles["coverage"]["required"].append({"output": "O03", "owner": "S0", "step": "S0.03"})
        other = copy.deepcopy(self.roles["coverage"]["mappings"][0])
        other["output"] = "O03"
        self.roles["coverage"]["mappings"].append(other)
        _write(
            self.root / "policy.json",
            {
                "format": 1,
                "rows": [
                    {
                        "id": output,
                        "owner_slice": "S0",
                        "mechanical_steps": [
                            {
                                "slice": "S0",
                                "step": "S0.03",
                                "path": "spec.md",
                                "line": 2,
                                "text": "S0.03 declares HTTP bounds.",
                            }
                        ],
                    }
                    for output in ("O02", "O03")
                ],
            },
        )
        self.references = {
            "format": 1,
            "references": [{"path": "spec.md", "sections": ["1", "1.2"], "phrase": "declares HTTP bounds"}],
        }
        self.prepare()

    def prepare(self) -> None:
        _write(self.root / "roles.json", self.roles)
        _write(self.root / "references.json", self.references)
        snapshots = self.root / "frozen"
        snapshots.mkdir(exist_ok=True)
        rows = []
        for name in [
            "executor.json",
            "verifier.json",
            "recorder.json",
            "spec.md",
            "roles.json",
            "references.json",
            "policy.json",
        ]:
            path = self.root / name
            (snapshots / name).write_bytes(path.read_bytes())
            rows.append(
                {
                    "path": name,
                    "snapshot": name,
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "bytes": path.stat().st_size,
                }
            )
        self.manifest = {"format": 1, "coverage_scope": ["S0"], "files": rows}
        _write(snapshots / "manifest.json", self.manifest)

    def run_check(self, *, original: bool = True, formal: bool = True) -> dict[str, Any]:
        return check(
            self.root / "frozen/manifest.json",
            self.root / "roles.json",
            self.root / "references.json",
            root=self.root,
            method_source=self.methods if original else None,
            require_original=formal,
        )

    def test_complete_loading_and_step_bindings_pass(self) -> None:
        result = self.run_check()
        self.assertEqual(result["exit_code"], 0, result)
        self.assertTrue(result["original_bytes_checked"])

    def test_public_offline_check_does_not_claim_original_verification(self) -> None:
        result = self.run_check(original=False, formal=False)
        self.assertEqual(result["exit_code"], 2, result)
        self.assertFalse(result["original_bytes_checked"])
        self.assertEqual(self.run_check(original=False, formal=True)["exit_code"], 1)

    def test_missing_role_or_template_or_original_receipt_fails_closed(self) -> None:
        baseline = copy.deepcopy(self.roles)
        for defect in (
            "role",
            "template",
            "original",
            "current",
            "trajectory",
            "supply",
            "same-unit",
            "coverage-section",
        ):
            self.roles = copy.deepcopy(baseline)
            if defect == "role":
                del self.roles["roles"]["recorder"]
            elif defect == "template":
                self.roles["roles"]["executor"]["methods"] = [
                    m for m in self.roles["roles"]["executor"]["methods"] if m["id"] != "template"
                ]
            elif defect in {"original", "current"}:
                self.roles["roles"]["verifier"]["methods"][0][defect]["path"] = "absent.json"
            elif defect == "trajectory":
                self.roles["roles"]["verifier"]["methods"][0]["full_read"]["value"] = ""
            elif defect == "coverage-section":
                del self.roles["coverage"]
            elif defect == "supply":
                self.roles["roles"]["recorder"]["supply"]["pointer"] = "/missing"
            else:
                self.roles["roles"]["verifier"]["unit"] = "executor"
            self.prepare()
            with self.subTest(defect=defect):
                self.assertEqual(self.run_check()["exit_code"], 1)

    def test_receipt_outside_frozen_input_or_modified_source_fails(self) -> None:
        self.manifest["files"] = [row for row in self.manifest["files"] if row["path"] != "executor.json"]
        _write(self.root / "frozen/manifest.json", self.manifest)
        self.assertEqual(self.run_check()["exit_code"], 1)
        self.prepare()
        (self.root / "executor.json").write_text("{}", encoding="utf-8")
        self.assertEqual(self.run_check()["exit_code"], 1)

    def test_original_method_drift_fails(self) -> None:
        (self.methods / "template.md").write_text("changed source", encoding="utf-8")
        self.assertEqual(self.run_check()["exit_code"], 1)

    def test_nonexistent_section_or_range_endpoint_fails(self) -> None:
        for section in ("9", "1\u20139", "1.2\u20131.3"):
            self.references["references"][0]["sections"] = [section]
            self.prepare()
            with self.subTest(section=section):
                self.assertEqual(self.run_check()["exit_code"], 1)

    def test_b_cv01_o02_missing_s003_cannot_pass_on_output_name_alone(self) -> None:
        self.roles["coverage"]["mappings"][0]["step"] = "S0.01"
        self.prepare()
        result = self.run_check()
        self.assertEqual(result["exit_code"], 1)
        self.assertTrue(any("B-CV" in error for error in result["errors"]))

    def test_declared_requirements_cannot_shrink_the_frozen_policy(self) -> None:
        self.roles["coverage"]["required"] = [
            row for row in self.roles["coverage"]["required"] if row["output"] != "O02"
        ]
        self.roles["coverage"]["mappings"] = [
            row for row in self.roles["coverage"]["mappings"] if row["output"] != "O02"
        ]
        self.prepare()
        result = self.run_check()
        self.assertEqual(result["exit_code"], 1)
        self.assertTrue(any("B-CV" in error for error in result["errors"]))

    def test_source_path_cannot_escape_or_redirect(self) -> None:
        for path in ("../spec.md", "/spec.md"):
            self.manifest["files"][0]["path"] = path
            _write(self.root / "frozen/manifest.json", self.manifest)
            with self.subTest(path=path):
                self.assertEqual(self.run_check()["exit_code"], 1)
        self.prepare()
        target = self.root / "spec.md"
        original = target.read_bytes()
        target.unlink()
        (self.root / "redirected.md").write_bytes(original)
        target.symlink_to(self.root / "redirected.md")
        self.assertEqual(self.run_check()["exit_code"], 1)

    def test_offline_viewer_guard_detects_js_or_embedded_notice_loss(self) -> None:
        for relative in (SOURCES, STATIC):
            shutil.copytree(ROOT / relative, self.root / relative)
        for name in ("pyproject.toml", "MANIFEST.in", "skills/fairy/scripts/requirements-runtime.lock"):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, path)
        project_data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        package = Path("skills/fairy/scripts/astrofairy")
        for name in project_data["tool"]["setuptools"]["package-data"]["astrofairy"]:
            destination = self.root / package / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / package / name, destination)
        self.assertEqual(check_assets(self.root), [])
        notice = self.root / STATIC / "THIRD_PARTY_NOTICES.txt"
        original = notice.read_bytes()
        notice.write_bytes(original.replace(b"SAM RUSHING", b"OMITTED"))
        self.assertTrue(check_assets(self.root))
        notice.write_bytes(original)
        script = self.root / STATIC / "cytoscape.min.js"
        original_script = script.read_bytes()
        script.write_bytes(original_script + b"\nchanged")
        self.assertTrue(check_assets(self.root))
        script.write_bytes(original_script)
        self.assertEqual(check_assets(self.root), [])
        project = self.root / "pyproject.toml"
        project.write_text(
            project.read_text(encoding="utf-8").replace(
                '"viewer_static/app.js"', '"viewer_static/missing.js"'
            ),
            encoding="utf-8",
        )
        self.assertTrue(any("package data omits" in error for error in check_assets(self.root)))


if __name__ == "__main__":
    unittest.main()
