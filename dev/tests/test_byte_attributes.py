from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from dev.check import byte_attribute_checks


class ByteAttributeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.git = shutil.which("git")
        if self.git is None:
            self.fail("Git is required for source attribute checks")
        subprocess.run([self.git, "init", "--quiet", str(self.root)], check=True, capture_output=True)
        self.source = self.root / "sample.source"
        self.record = self.root / "docs/plans/example/evidence/LICENSE"
        self.record.parent.mkdir(parents=True)
        for path in (self.source, self.record):
            path.write_bytes(b"Original upstream\r\nbytes\r\n")
        self.authored = self.root / "ordinary.md"
        self.authored.write_bytes(b"Ordinary authored\r\ntext\r\n")
        self.files = [self.source, self.record]
        self.rules = (
            "* text=auto eol=lf\n"
            "*.source -text -eol -ident -filter -working-tree-encoding\n"
            "docs/plans/** -text -eol -ident -filter -working-tree-encoding\n"
        )
        self.attributes = self.root / ".gitattributes"
        self.attributes.write_text(self.rules, encoding="utf-8")

    def test_authority_crlf_is_preserved_in_real_index_and_coverage_is_nonempty(self) -> None:
        self.assertEqual(byte_attribute_checks(self.root, self.files), [])
        subprocess.run([self.git, "add", "--", "."], cwd=self.root, check=True, capture_output=True)
        for path in self.files:
            actual = subprocess.check_output(
                [self.git, "show", ":" + path.relative_to(self.root).as_posix()], cwd=self.root
            )
            self.assertEqual(actual, path.read_bytes())
        ordinary = subprocess.check_output([self.git, "show", ":ordinary.md"], cwd=self.root)
        self.assertEqual(ordinary, b"Ordinary authored\ntext\n")
        self.assertTrue(byte_attribute_checks(self.root, []))

    def test_missing_rules_late_overrides_and_info_attributes_fail(self) -> None:
        for rule in self.rules.splitlines()[1:]:
            with self.subTest(missing=rule):
                self.attributes.write_text(self.rules.replace(rule + "\n", ""), encoding="utf-8")
                self.assertTrue(byte_attribute_checks(self.root, self.files))
        self.attributes.write_text(self.rules, encoding="utf-8")
        for override in (
            "* text=auto",
            "* eol=crlf",
            "* ident",
            "* filter=unexecuted-test-filter",
            "* working-tree-encoding=UTF-16",
        ):
            with self.subTest(override=override):
                self.attributes.write_text(self.rules + override + "\n", encoding="utf-8")
                self.assertTrue(byte_attribute_checks(self.root, self.files))
        self.attributes.write_text(self.rules, encoding="utf-8")
        higher = self.root / ".git/info/attributes"
        higher.write_text("* text=auto eol=lf\n", encoding="utf-8")
        self.assertTrue(byte_attribute_checks(self.root, self.files))
        higher.unlink()
        self.assertEqual(byte_attribute_checks(self.root, self.files), [])
