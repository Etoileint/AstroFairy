from __future__ import annotations

import re
import shutil
import tempfile
import unittest
from pathlib import Path

from dev.check_interface_docs import ROOT, SURFACES, check


class InterfaceDocTests(unittest.TestCase):
    def test_operation_declaration_rejects_each_stale_value_missing_and_duplicate(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in [
                *SURFACES,
                "skills/fairy/scripts/astrofairy/_contracts.py",
                "skills/fairy/scripts/astrofairy/_store.py",
            ]:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)
            name = "docs/guides/operation.md"
            path = root / name
            original = path.read_text(encoding="utf-8")
            self.assertEqual(check(root), [])
            pattern = r"store (\d+), protocol (\d+), stage packet (\d+) and receipt projection (\d+)"
            declaration = re.search(pattern, original)
            if declaration is None:
                self.fail("Operation guide must declare all four current formats")
            for index in range(1, 5):
                with self.subTest(stale_field=index):
                    start, end = declaration.span(index)
                    changed = str(int(declaration.group(index)) + 1)
                    path.write_text(original[:start] + changed + original[end:], encoding="utf-8")
                    self.assertEqual(len(check(root)), 1)
                    self.assertIn(name, check(root)[0])
            for label, text in (
                ("missing", original[: declaration.start()] + original[declaration.end() :]),
                ("duplicate", original + "\n" + declaration.group()),
            ):
                with self.subTest(declaration=label):
                    path.write_text(text, encoding="utf-8")
                    self.assertEqual(len(check(root)), 1)
                    self.assertIn(name, check(root)[0])
            path.write_text(original, encoding="utf-8")
            self.assertEqual(check(root), [])

    def test_current_declarations_and_stale_protocol(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            names = [
                *SURFACES,
                "skills/fairy/scripts/astrofairy/_contracts.py",
                "skills/fairy/scripts/astrofairy/_store.py",
            ]
            for name in names:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)
            self.assertEqual(check(root), [])
            path = root / "skills/fairy/references/host.md"
            original = path.read_text(encoding="utf-8")
            path.write_text(re.sub(r"(uses protocol )\d+", r"\g<1>0", original, count=1), encoding="utf-8")
            self.assertTrue(any(path.relative_to(root).as_posix() in error for error in check(root)))
            path.write_text(original + "\n" + original, encoding="utf-8")
            self.assertTrue(any(path.relative_to(root).as_posix() in error for error in check(root)))
            path.write_text(original, encoding="utf-8")
            path = root / "README.zh-CN.md"
            path.write_text("No current declaration", encoding="utf-8")
            self.assertTrue(any("README.zh-CN.md" in error for error in check(root)))
