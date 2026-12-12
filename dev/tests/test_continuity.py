from __future__ import annotations

import base64
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dev import check, evidence, notes
from dev._records import (
    ROOT,
    check_links,
    digest_bytes,
    evaluation_path,
    git,
    json_bytes,
    json_value,
    new_output,
    read_object,
    source_file,
    tool_environment,
    worktree_changes,
)


class ContinuityTests(unittest.TestCase):
    def setUp(self) -> None:
        parent = ROOT / ".test-runs"
        parent.mkdir(exist_ok=True)
        temporary = tempfile.TemporaryDirectory(dir=parent)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        git("init", root=self.root)
        (self.root / "pyproject.toml").write_text(
            '[project.urls]\nHomepage="https://github.com/Etoileint/AstroFairy"\n', encoding="utf-8"
        )
        (self.root / ".gitignore").write_text(".evaluation/\n", encoding="utf-8")
        (self.root / "source.txt").write_bytes(b"original\n")
        self.baseline = self.commit()

    def commit(self) -> str:
        git("add", ".", root=self.root)
        git(
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-m",
            "fixture",
            root=self.root,
        )
        return git("rev-parse", "HEAD", root=self.root).decode().strip()

    def note(self) -> Path:
        path = notes.create("work", "Work record", ["release"], "checkpoint", None, root=self.root)
        text = path.read_text(encoding="utf-8").replace(
            "<!-- FILL -->", "Observed fixture; no product claim."
        )
        path.write_text(text, encoding="utf-8")
        return path

    def test_document_targets_exclude_local_evidence_even_when_present(self) -> None:
        private = self.root / ".evaluation/run.json"
        private.parent.mkdir()
        private.write_text("{}", encoding="utf-8")
        public = self.root / "docs/run.json"
        public.parent.mkdir()
        public.write_bytes(private.read_bytes())
        targets = check.document_targets(self.root)
        self.assertIn("docs/run.json", targets)
        self.assertIn("docs", targets)
        self.assertIn("source.txt", targets)
        self.assertNotIn(".evaluation/run.json", targets)
        self.assertNotIn(".evaluation", targets)

    def test_checkpoint_binds_changed_bytes_and_reproducing_commit(self) -> None:
        path = self.note()
        (self.root / "source.txt").write_bytes(b"changed\n")
        notes.capture(path, root=self.root)
        state = read_object(path.with_name("state.json"))
        self.assertEqual(
            state["changes"],
            [{"path": "source.txt", "kind": "file", "mode": "100644", **digest_bytes(b"changed\n")}],
        )
        final = self.commit()
        notes.verify_state(path, final, root=self.root)
        with self.assertRaisesRegex(ValueError, "does not reproduce"):
            notes.verify_state(path, self.baseline, root=self.root)

    def test_capture_detects_bytes_even_when_git_normalizes_line_endings(self) -> None:
        (self.root / ".gitattributes").write_text("*.txt text eol=lf\n", encoding="utf-8")
        baseline = self.commit()
        (self.root / "source.txt").write_bytes(b"original\r\n")
        self.assertEqual(git("diff", "--name-only", root=self.root), b"")
        rows = worktree_changes(baseline, root=self.root)
        self.assertEqual(rows[0]["sha256"], digest_bytes(b"original\r\n")["sha256"])

    def test_note_rejects_unknown_fields_unfinished_content_and_tampered_state(self) -> None:
        path = notes.create("work", "Work", ["release"], "checkpoint", None, root=self.root)
        with self.assertRaisesRegex(ValueError, "Finish"):
            notes.parse_note(path, root=self.root)
        text = path.read_text(encoding="utf-8").replace("<!-- FILL -->", "Recorded observation.")
        path.write_text(text.replace("+++\n", '+++\nunknown="value"\n', 1), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unknown"):
            notes.parse_note(path, root=self.root)
        path.write_text(text, encoding="utf-8")
        path.with_name("state.json").write_bytes(b"{}\n")
        with self.assertRaisesRegex(ValueError, "digest"):
            notes.parse_note(path, root=self.root)

    def test_historical_reference_survives_rename_but_live_reference_does_not(self) -> None:
        (self.root / "source.txt").rename(self.root / "renamed.txt")
        pinned = f"https://github.com/Etoileint/AstroFairy/blob/{self.baseline}/source.txt"
        check_links(f"[Original]({pinned})", self.root / "README.md", root=self.root)
        with self.assertRaisesRegex(ValueError, "Missing"):
            check_links("[Live](source.txt)", self.root / "README.md", root=self.root)
        with self.assertRaises(subprocess.CalledProcessError):
            check_links(f"[Absent]({pinned}.absent)", self.root / "README.md", root=self.root)
        with self.assertRaisesRegex(ValueError, "immutable"):
            check_links(
                "[Mutable](https://github.com/Etoileint/AstroFairy/blob/main/source.txt)",
                self.root / "README.md",
                root=self.root,
            )

    def test_checkpoint_records_file_replaced_by_directory(self) -> None:
        (self.root / "source.txt").unlink()
        (self.root / "source.txt").mkdir()
        (self.root / "source.txt/child").write_bytes(b"new")
        rows = worktree_changes(self.baseline, root=self.root)
        self.assertEqual(rows[0], {"path": "source.txt", "kind": "deleted"})
        self.assertEqual(rows[1]["path"], "source.txt/child")

    def test_source_links_and_execution_root_refuse_redirection(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            outside = Path(temporary)
            (outside / "report.md").write_bytes(b"foreign")
            link = self.root / "report.md"
            try:
                link.symlink_to(outside / "report.md")
                (self.root / ".evaluation").symlink_to(outside, target_is_directory=True)
            except OSError as exc:
                self.skipTest("Host did not permit symlinks: " + str(exc))
            with self.assertRaisesRegex(ValueError, "redirect"):
                source_file(link, root=self.root)
            with self.assertRaises(ValueError):
                new_output(self.root / ".evaluation/escaped", root=self.root)
            self.assertFalse((outside / "escaped").exists())

    def test_replacement_refs_cannot_change_immutable_blob_inventory(self) -> None:
        original = self.baseline
        (self.root / "source.txt").write_bytes(b"replacement\n")
        replacement = self.commit()
        git("replace", original, replacement, root=self.root)
        self.assertEqual(git("show", original + ":source.txt", root=self.root), b"original\n")

    def test_redirected_source_ancestor_is_refused(self) -> None:
        if not hasattr(Path, "symlink_to"):
            self.skipTest("No symlink API")
        directory = self.root / "owned"
        directory.mkdir()
        (directory / "file.txt").write_bytes(b"owned")
        baseline = self.commit()
        directory.rename(self.root / "elsewhere")
        try:
            directory.symlink_to(self.root / "elsewhere", target_is_directory=True)
        except OSError as exc:
            self.skipTest("Host did not permit a symlink: " + str(exc))
        with self.assertRaisesRegex(ValueError, "redirected ancestors"):
            worktree_changes(baseline, root=self.root)

    def test_note_index_is_derived_and_topic_selected(self) -> None:
        path = self.note()
        rendered = notes.index(root=self.root)
        self.assertIn(path.parent.name.encode(), rendered)
        metadata, _ = notes.parse_note(path, root=self.root)
        self.assertEqual(metadata["topics"], ["release"])
        path.write_text(
            path.read_text(encoding="utf-8").replace('title = "Work record"', 'title = "Revised record"'),
            encoding="utf-8",
        )
        self.assertNotEqual(notes.index(root=self.root), rendered)

    def test_git_observation_is_not_redirected_by_hook_environment(self) -> None:
        with patch.dict("os.environ", {"GIT_DIR": "/nonexistent", "PYTHONPATH": "/nonexistent"}):
            self.assertNotIn("GIT_DIR", tool_environment())
            self.assertEqual(git("rev-parse", "HEAD", root=self.root).decode().strip(), self.baseline)

    def test_new_outputs_never_reuse_or_escape_owned_workspace(self) -> None:
        path = self.root / ".evaluation/new"
        created = new_output(path, root=self.root)
        self.assertEqual(evaluation_path(created, root=self.root), created)
        self.assertEqual(evaluation_path(path, root=self.root), created)
        with self.assertRaises(ValueError):
            evaluation_path(created.parent, root=self.root)
        with self.assertRaises(FileExistsError):
            new_output(path, root=self.root)
        with self.assertRaises(ValueError):
            new_output(self.root / "outside", root=self.root)


class EvidenceTests(unittest.TestCase):
    def record(self, *, framing: str = "plain-json") -> tuple[dict, list[str]]:
        data = b"fixture archive bytes"
        artifact = {"name": "fixture.zip", **digest_bytes(data)}
        record = {
            "id": "fixture",
            "source_commit": "1" * 40,
            "artifacts": [artifact],
            "acquisition": {
                "provider": "github-comments",
                "comments": [11, 12],
                "header": "AF_TECHNICAL_EVIDENCE_V1",
                "framing": framing,
            },
        }
        encoded = base64.b64encode(data).decode("ascii")
        bodies = []
        for number, part in enumerate((encoded[:12], encoded[12:]), 1):
            payload = json.dumps({**artifact, "part": number, "parts": 2, "encoding": "base64", "data": part})
            if framing == "markdown-json":
                payload = "```json\n" + payload + "\n```"
            bodies.append(record["acquisition"]["header"] + "\n" + payload)
        return record, bodies

    def test_packet_reconstruction_binds_order_size_and_hash_in_both_envelopes(self) -> None:
        for framing in ("plain-json", "markdown-json"):
            record, bodies = self.record(framing=framing)
            self.assertEqual(evidence.reconstruct(bodies[::-1], record), b"fixture archive bytes")
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                evidence.reconstruct(bodies[:1], record)
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                evidence.reconstruct([bodies[0], bodies[0]], record)
            record["artifacts"][0]["sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "identity"):
                evidence.reconstruct(bodies, record)

    def test_json_rejects_duplicate_keys_and_non_json_numbers(self) -> None:
        for data in ('{"sha256": "a", "sha256": "b"}', '{"bytes": NaN}'):
            with self.assertRaises(ValueError):
                json_value(data)

    def test_https_policy_refuses_downgrade_and_credentials(self) -> None:
        for url in ("http://github.com/file", "file:///tmp/file", "https://user:secret@github.com/file"):
            with self.assertRaises(ValueError), evidence.https_stream(url):
                self.fail("A rejected URL opened a stream")
        with self.assertRaisesRegex(ValueError, "downgrade"):
            evidence.HttpsRedirect().redirect_request(None, None, 302, "Found", {}, "http://cdn/file")

    def test_transfer_unavailable_is_distinct_from_verified_and_bad_bytes_leave_no_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            record, _ = self.record()
            record["acquisition"] = {"provider": "maintainer-transfer", "request": "Ask the owner"}
            output = root / ".evaluation/copy"
            result = evidence.fetch({}, record, output, root=root)
            self.assertEqual(result["state"], "unavailable")
            self.assertFalse(output.exists())
            supplied = root / "fixture.zip"
            supplied.write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "identity"):
                evidence.fetch({}, record, output, supplied=supplied, root=root)
            self.assertFalse((output / "receipt.json").exists())

    def test_catalog_schema_and_cross_field_contracts_reject_drift(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            directory = root / "docs/development"
            directory.mkdir(parents=True)
            value = evidence.catalog()
            shutil.copyfile(ROOT / "pyproject.toml", root / "pyproject.toml")
            for record in value["records"]:
                for report in record["reports"]:
                    path = root / report
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.touch()
            target = directory / "evidence-index.json"
            with patch("dev.evidence.commit_id", return_value="checked"):
                target.write_bytes(json_bytes(value))
                evidence.catalog(root=root)
                value["records"][0]["availability"] = "maintainer-transfer"
                target.write_bytes(json_bytes(value))
                with self.assertRaisesRegex(ValueError, "disagree"):
                    evidence.catalog(root=root)
                value["records"][0]["availability"] = "public"
                value["unknown"] = True
                target.write_bytes(json_bytes(value))
                with self.assertRaises(evidence.ValidationError):
                    evidence.catalog(root=root)
