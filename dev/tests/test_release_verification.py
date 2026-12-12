from __future__ import annotations

import io
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import unittest
import warnings
import zipfile
from contextlib import ExitStack
from pathlib import Path
from typing import Any
from unittest.mock import patch

from dev import _release
from dev._records import ROOT, digest_file, git, json_bytes, read_object, tool_environment
from dev._release import _check_runtime_identity
from dev._release_artifacts import Profile, tar_members, verify_artifacts, zip_members


class ArchiveTests(unittest.TestCase):
    def test_zip_refuses_escape_duplicate_and_symlink_before_extraction(self) -> None:
        for names in (("../escape",), ("same", "same"), ("/absolute",), ("a\\b",)):
            buffer = io.BytesIO()
            with warnings.catch_warnings(), zipfile.ZipFile(buffer, "w") as archive:
                warnings.simplefilter("ignore", UserWarning)
                for name in names:
                    item = zipfile.ZipInfo(name)
                    item.filename = name  # Preserve the wire spelling even on a Windows writer.
                    archive.writestr(item, b"content")
            self.assertIn(names[0].encode(), buffer.getvalue())
            with zipfile.ZipFile(buffer) as archive, self.assertRaises(ValueError):
                zip_members(archive)
        buffer = io.BytesIO()
        item = zipfile.ZipInfo("link")
        item.create_system = 3
        item.external_attr = (stat.S_IFLNK | 0o777) << 16
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr(item, b"target")
        with zipfile.ZipFile(buffer) as archive, self.assertRaisesRegex(ValueError, "entry type"):
            zip_members(archive)

    def test_zip_rejects_names_normalized_by_the_reader(self) -> None:
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("a/b", b"content")
        with zipfile.ZipFile(buffer) as archive:
            archive.infolist()[0].orig_filename = "a\\b"
            with self.assertRaisesRegex(ValueError, "name changed"):
                zip_members(archive)

    def test_tar_refuses_link_members_and_foreign_roots(self) -> None:
        for name, kind in (("package/link", tarfile.SYMTYPE), ("foreign/file", tarfile.REGTYPE)):
            buffer = io.BytesIO()
            with tarfile.open(fileobj=buffer, mode="w") as archive:
                item = tarfile.TarInfo(name)
                item.type = kind
                item.linkname = "outside" if kind == tarfile.SYMTYPE else ""
                archive.addfile(item, io.BytesIO(b""))
            buffer.seek(0)
            with tarfile.open(fileobj=buffer) as archive, self.assertRaises(ValueError):
                tar_members(archive, prefix="package/")


class ReleaseVerificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        parent = ROOT / ".test-runs"
        parent.mkdir(exist_ok=True)
        cls.temporary = tempfile.TemporaryDirectory(dir=parent)
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.fixture = Path(cls.temporary.name)
        source = cls.fixture / "source"
        source.mkdir()
        project = """[build-system]
requires = ["setuptools", "wheel"]
build-backend = "setuptools.build_meta"
[project]
name = "astrofairy"
dynamic = ["version"]
readme = "README.md"
requires-python = ">=3.12"
license = "Apache-2.0"
license-files = ["LICENSE"]
dependencies = []
[project.scripts]
astrofairy = "astrofairy:main"
[tool.setuptools.dynamic]
version = {attr = "astrofairy._version.__version__"}
[tool.setuptools]
include-package-data = false
[tool.setuptools.packages.find]
where = ["skills/fairy/scripts"]
include = ["astrofairy*"]
"""
        inputs = {
            "pyproject.toml": project,
            "README.md": "# Fixture\n\nA packaging verification fixture.\n",
            "LICENSE": "Fixture license bytes\n",
            "skills/fairy/LICENSE": "Fixture license bytes\n",
            "skills/fairy/SKILL.md": "# Fixture\n",
            "skills/fairy/scripts/astrofairy/__init__.py": "def main():\n    pass\n",
            "skills/fairy/scripts/astrofairy/_version.py": '__version__ = "1.2.3a4"\n',
            "MANIFEST.in": "include requirements-dev.lock\nrecursive-include skills *.md\n",
        }
        for name, value in inputs.items():
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(value, encoding="utf-8")
        shutil.copyfile(ROOT / "requirements-dev.lock", source / "requirements-dev.lock")
        cls.profile = Profile(source, frozenset([*inputs, "requirements-dev.lock"]))
        cls.artifacts = cls.fixture / "artifacts"
        subprocess.run(
            [sys.executable, "-B", "-m", "build", "--no-isolation", "--outdir", str(cls.artifacts)],
            cwd=source,
            env=tool_environment(),
            capture_output=True,
            check=True,
        )
        with zipfile.ZipFile(cls.artifacts / "fairy.zip", "w") as archive:
            for name in cls.profile.skill():
                archive.write(source / "skills" / name, name)

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(dir=self.fixture)
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        for path in self.artifacts.iterdir():
            shutil.copyfile(path, self.directory / path.name)

    def rewrite_wheel(self, update: Any) -> None:
        path = self.directory / self.profile.artifacts[0]
        with zipfile.ZipFile(path) as archive:
            members = zip_members(archive)
        update(members)
        with zipfile.ZipFile(path, "w") as archive:
            for name, value in members.items():
                archive.writestr(name, value)

    def test_real_standard_build_matches_frozen_source_and_profile(self) -> None:
        mappings = verify_artifacts(self.profile, self.directory)
        self.assertEqual({row["artifact"] for row in mappings}, {"wheel", "sdist", "skill"})

    def test_installed_identity_rejects_stale_versions_and_foreign_import(self) -> None:
        prefix = self.directory / "venv"
        correct = {
            "path": str(prefix / "lib/astrofairy/__init__.py"),
            "runtime_version": self.profile.version,
            "metadata_version": self.profile.version,
        }
        _check_runtime_identity(correct, prefix, self.profile.version, installed=True)
        for key in ("runtime_version", "metadata_version"):
            for equivalent in ("01.02.03a04", "0!1.2.3a4", "v1.2.3-alpha.4"):
                with self.subTest(field=key, equivalent=equivalent):
                    _check_runtime_identity(
                        {**correct, key: equivalent}, prefix, self.profile.version, installed=True
                    )
        for key, value in (
            ("runtime_version", "0.0.0"),
            ("metadata_version", "0.0.0"),
            ("runtime_version", "1.2"),
            ("runtime_version", "1.2.3.0a4"),
            ("runtime_version", "1.2.3a4+local"),
            ("runtime_version", "1!1.2.3a4"),
            ("runtime_version", "not-a-version"),
            ("metadata_version", None),
            ("path", str(self.directory / "source/astrofairy/__init__.py")),
            ("path", str(prefix / "../source/astrofairy/__init__.py")),
            ("path", None),
        ):
            with self.subTest(field=key, value=value), self.assertRaises(ValueError):
                _check_runtime_identity({**correct, key: value}, prefix, self.profile.version, installed=True)
        portable = {**correct, "metadata_version": None}
        _check_runtime_identity(portable, prefix, self.profile.version, installed=False)
        with self.assertRaises(ValueError):
            _check_runtime_identity(correct, prefix, self.profile.version, installed=False)
        with self.assertRaises(ValueError):
            _check_runtime_identity(
                {**portable, "runtime_version": "0.0.0"}, prefix, self.profile.version, installed=False
            )

    def test_missing_extra_runtime_and_record_corruption_are_rejected(self) -> None:
        mutations = (
            lambda rows: rows.pop("astrofairy/__init__.py"),
            lambda rows: rows.update({"astrofairy/unexpected.py": b"injected"}),
            lambda rows: rows.update({"astrofairy/__init__.py": b"tampered"}),
            lambda rows: rows.update({self.profile.base + ".dist-info/RECORD": b"bad,sha256=bad,0\n"}),
        )
        for update in mutations:
            shutil.copyfile(
                self.artifacts / self.profile.artifacts[0], self.directory / self.profile.artifacts[0]
            )
            self.rewrite_wheel(update)
            with self.assertRaises(ValueError):
                verify_artifacts(self.profile, self.directory)

    def test_unknown_artifact_and_modified_portable_payload_are_rejected(self) -> None:
        extra = self.directory / "old.whl"
        extra.write_bytes(b"old")
        with self.assertRaisesRegex(ValueError, "distribution files"):
            verify_artifacts(self.profile, self.directory)
        extra.unlink()
        with zipfile.ZipFile(self.directory / "fairy.zip", "w") as archive:
            archive.writestr("fairy/SKILL.md", b"changed")
        with self.assertRaisesRegex(ValueError, "member set"):
            verify_artifacts(self.profile, self.directory)

    def test_build_hook_cannot_change_frozen_source_and_still_receive_pass(self) -> None:
        root = self.directory / "repository"
        root.mkdir()
        for name in self.profile.files:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.profile.source / name, target)
        (root / "dev").mkdir()
        shutil.copyfile(ROOT / "dev/package_skill.py", root / "dev/package_skill.py")
        (root / "setup.py").write_text(
            "from pathlib import Path\nfrom setuptools import setup\n"
            'Path("README.md").write_text("mutated by build hook\\n", encoding="utf-8")\nsetup()\n',
            encoding="utf-8",
        )
        git("init", root=root)
        git("add", ".", root=root)
        git(
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-m",
            "fixture",
            root=root,
        )
        commit = git("rev-parse", "HEAD", root=root).decode().strip()
        workspace = root / ".evaluation/candidate"
        with self.assertRaisesRegex(ValueError, "Frozen source member changed: README.md"):
            _release.build(commit, workspace, root=root)
        receipts = list((workspace / "runs").glob("build-*/receipt.json"))
        self.assertEqual(read_object(receipts[0])["state"], "failed")


class ReleaseRecordTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.workspace = Path(self.temporary.name)
        for name in ("source.json", "candidate.json"):
            (self.workspace / name).write_bytes(b"{}\n")

    def test_receipt_binds_raw_observations_and_exact_candidate(self) -> None:
        run = _release.Runs(self.workspace, "smoke", "1" * 40)
        run.run([sys.executable, "-B", "-c", "print('observed')"], self.workspace)
        record = run.finish({"scope": "fixture"})
        self.assertEqual(record["bindings"]["candidate"], digest_file(self.workspace / "candidate.json"))
        self.assertEqual(len(record["evidence"]), 2)
        (self.workspace / "candidate.json").write_bytes(b'{"changed":true}\n')
        self.assertNotEqual(record["bindings"]["candidate"], digest_file(self.workspace / "candidate.json"))
        self.assertEqual(read_object(run.path / "receipt.json")["state"], "passed")

    def test_command_failure_preserves_exit_and_raw_output_without_pass(self) -> None:
        run = _release.Runs(self.workspace, "smoke", "1" * 40)
        with self.assertRaises(ValueError):
            run.run(
                [sys.executable, "-B", "-c", "print('failed observation');raise SystemExit(9)"],
                self.workspace,
            )
        record = read_object(run.path / "receipt.json")
        self.assertEqual(record["commands"][0]["exit"], 9)
        self.assertNotEqual(record["state"], "passed")
        self.assertIn(b"failed observation", (self.workspace / record["commands"][0]["stdout"]).read_bytes())
        with self.assertRaises(ValueError):
            run.finish({"scope": "fixture"})

    def test_export_attributes_cannot_silently_change_authoritative_tree(self) -> None:
        root = self.workspace / "repository"
        root.mkdir()
        git("init", root=root)
        (root / "important.txt").write_bytes(b"must be present")
        (root / ".gitattributes").write_text("important.txt export-ignore\n", encoding="utf-8")
        git("add", ".", root=root)
        git(
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-m",
            "fixture",
            root=root,
        )
        commit = git("rev-parse", "HEAD", root=root).decode().strip()
        run = _release.Runs(self.workspace, "build", commit)
        with self.assertRaisesRegex(ValueError, "omitted"):
            _release.export_source(commit, self.workspace, run, root=root)
        self.assertFalse((self.workspace / "source").exists())

    def test_report_marks_stale_bindings_and_missing_raw_evidence(self) -> None:
        run = _release.Runs(self.workspace, "smoke", "1" * 40)
        run.run([sys.executable, "-B", "-c", "print('observation')"], self.workspace)
        run.finish({"scope": "fixture"})
        with patch_report(self.workspace):
            self.assertEqual(_release.report(self.workspace)["observations"][0]["state"], "passed")
            (run.path / "000.stdout").unlink()
            self.assertEqual(_release.report(self.workspace)["observations"][0]["state"], "unverifiable")
            (self.workspace / "candidate.json").write_bytes(json_bytes({"changed": True}))
            self.assertEqual(_release.report(self.workspace)["observations"][0]["state"], "stale")

    def test_report_refuses_incomplete_evidence_inventory(self) -> None:
        run = _release.Runs(self.workspace, "smoke", "1" * 40)
        run.run([sys.executable, "-B", "-c", "print('observation')"], self.workspace)
        record = run.finish({"scope": "fixture"})
        record["evidence"] = record["evidence"][:1]
        (run.path / "receipt.json").write_bytes(json_bytes(record))
        with patch_report(self.workspace):
            self.assertEqual(_release.report(self.workspace)["observations"][0]["state"], "unverifiable")

    def test_failed_download_attempt_is_recorded(self) -> None:
        artifacts = self.workspace / "downloaded"
        artifacts.mkdir()
        candidate = {"source_commit": "1" * 40, "artifacts": [{"name": "missing.zip"}]}
        with (
            patch("dev._release.workspace_path", return_value=self.workspace),
            patch("dev._release.verify", return_value=(candidate, None)),
            self.assertRaisesRegex(ValueError, "attachment set"),
        ):
            _release.verify_downloads(self.workspace, artifacts)
        receipts = list((self.workspace / "runs").glob("downloads-*/receipt.json"))
        self.assertEqual(len(receipts), 1)
        self.assertEqual(read_object(receipts[0])["state"], "failed")


def patch_report(workspace: Path) -> Any:
    stack = ExitStack()
    stack.enter_context(patch("dev._release.workspace_path", return_value=workspace))
    stack.enter_context(patch("dev._release.verify", return_value=({"source_commit": "1" * 40}, None)))
    return stack
