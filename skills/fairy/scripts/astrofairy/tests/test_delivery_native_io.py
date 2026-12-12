from __future__ import annotations

import hashlib
import os
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch

import bagit

from astrofairy import FairyError, Workshop
from astrofairy._paths import native_path, windows_logical_path, windows_native_path
from astrofairy.tests._support import WorkshopTest


class DeliveryNativeIoTests(WorkshopTest):
    @unittest.skipUnless(os.name == "nt", "Native Windows extended-path I/O")
    def test_native_windows_deep_delivery_observation_and_repair(self) -> None:
        parent = self.home.parent
        home = parent / ("d" * max(4, 160 - len(str(parent)) - 1))
        self.addCleanup(shutil.rmtree, native_path(home))
        original = self.workshop
        with Workshop(home) as worker:
            self.workshop = worker
            try:
                task = worker.start("Deliver through native Windows paths")
                member = "nested/" + "n" * 60 + "/a%0A😀.txt"
                self.produce(task, "Native verified payload", path=member)
                delivery = self.finish(task)
                artifact = Path(delivery["files"][member])
                self.assertGreaterEqual(len(str(artifact).encode("utf-16-le")) // 2, 260)
                self.assertFalse(str(artifact).startswith("\\\\?\\"))
                self.assertEqual(native_path(artifact).read_bytes(), b"Native verified payload")
                self.assertEqual(worker.next(task)["delivery"]["state"], "unverified")
                self.assertEqual(worker.deliver(task)["state"], "validated")
                native_path(artifact).write_bytes(b"corrupt")
                with self.assertRaises(FairyError):
                    worker.deliver(task)
                repaired = worker.deliver(task, repair=True)
                self.assertEqual(repaired["state"], "validated")
                self.assertEqual(
                    native_path(Path(repaired["files"][member])).read_bytes(), b"Native verified payload"
                )
            finally:
                self.workshop = original

    def test_generation_and_validation_never_change_the_process_working_directory(self) -> None:
        task = self.workshop.start("Deliver without changing process cwd")
        self.produce(task)
        self.refine(task)
        self.workshop.submit(task, {"op": "check", "expected_context": self.workshop.state(task).context})
        self.semantic(task)
        cwd = Path.cwd()
        with patch("os.chdir", side_effect=AssertionError("Process cwd must remain unchanged")):
            result = self.workshop.submit(
                task,
                {"op": "close", "outcome": "complete", "expected_context": self.workshop.state(task).context},
            )
            self.assertEqual(result["delivery"]["state"], "validated")
            self.assertEqual(self.workshop.deliver(task)["state"], "validated")
        self.assertEqual(Path.cwd(), cwd)

    def test_percent_names_have_single_pass_rfc_encoding_and_independent_full_validation(self) -> None:
        for name in ("a%.txt", "a%0A.txt", "a%25.txt", "中文 空格.txt", "sub/a%2F.txt"):
            with self.subTest(name=name):
                task = self.workshop.start("Deliver exact member identities")
                self.produce(task, path=name)
                self.finish(task)
                delivery = self.workshop.deliver(task)
                self.assertEqual(delivery["state"], "validated")
                root = Path(delivery["bag_path"])
                self.assertTrue(bagit.Bag(str(root)).validate())
                for algorithm in ("sha256", "sha512"):
                    manifest = (root / f"manifest-{algorithm}.txt").read_text(encoding="utf-8")
                    self.assertIn("data/" + name.replace("%", "%25"), manifest)
                    member = root / "data" / name
                    self.assertIn(hashlib.new(algorithm, member.read_bytes()).hexdigest(), manifest)

    def test_windows_path_adapter_has_lossless_drive_and_unc_identities(self) -> None:
        for value in (
            r"C:\approved\目录\file.txt",
            r"\\server\share\approved\file.txt",
            r"\\server\COM1\file.txt",
        ):
            with self.subTest(value=value):
                converted = windows_native_path(value)
                self.assertTrue(converted.startswith("\\\\?\\"))
                self.assertEqual(windows_logical_path(converted), value)
                self.assertEqual(windows_native_path(converted), converted)
        for value in (
            r"C:relative",
            r"\relative",
            r"\\.\NUL",
            r"\\?\GLOBALROOT\Device\HarddiskVolume1",
            "C:\\approved\\trailing.\\file",
            "C:\\approved\\trailing \\file",
            "C:\\approved\\..\\file",
            r"C:\approved\NUL.txt",
            "\\\\server\\share.\\file",
            "\\\\server\\share \\file",
            r"\\server?\share\file",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                windows_native_path(value)

    def test_windows_length_bound_uses_utf16_units_including_non_bmp(self) -> None:
        with self.assertRaisesRegex(ValueError, "UTF16"):
            windows_native_path("C:\\" + "\\".join(["😀" * 100] * 170))

    def test_nonstandard_raw_percent_manifest_is_refused_during_parsing(self) -> None:
        task = self.workshop.start("Reject nonstandard manifest encoding")
        self.produce(task, path="a%2F.txt")
        root = Path(self.finish(task)["bag_path"])
        for algorithm in ("sha256", "sha512"):
            manifest = root / f"manifest-{algorithm}.txt"
            text = manifest.read_text(encoding="utf-8")
            manifest.write_text(text.replace("a%252F.txt", "a%2F.txt"), encoding="utf-8")
        with self.assertRaises(bagit.BagError):
            bagit.Bag(str(root))
