from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import TYPE_CHECKING, Any
from unittest.mock import patch

import astrofairy
from astrofairy import FairyError
from astrofairy._library import Library

from dev._process_cases import combined
from dev._release_artifacts import Profile
from dev.check_process_integration import ROOT, identity, main, supplies

if TYPE_CHECKING:
    from astrofairy._sharing import SharingContext


class ProcessIntegrationToolTests(unittest.TestCase):
    def test_artifact_envelope_matches_the_three_consumed_names(self) -> None:
        package = Path(astrofairy.__file__).parent
        sources = [
            {"name": path.relative_to(package).as_posix(), **identity(path)}
            for path in sorted(package.rglob("*"))
            if path.is_file()
            and "tests" not in path.relative_to(package).parts
            and path.name != "_version.py"
            and path.suffix in {".py", ".json", ".js", ".css", ".html", ".txt"}
        ]
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            report, verification, wrapper = (
                base / name for name in ("browser.json", "review.json", "supply.json")
            )
            report.write_text(
                json.dumps(
                    {
                        "status": "passed",
                        "main_source_unchanged": True,
                        "browser": {
                            "status": "passed",
                            "fragment_cleared": True,
                            "CSP_violations_normal": [],
                            "credential_in_network_url": False,
                            "external_requests": [],
                            "forced_fallback_text_visible": True,
                            "forced_fallback_violations": ["Controlled fallback"],
                        },
                    }
                ),
                encoding="utf-8",
            )
            verification.write_text('{"finding_counts":{"open_product_defects":0}}', encoding="utf-8")
            directory = base / "artifacts"
            directory.mkdir()
            names = Profile(ROOT, frozenset()).artifacts
            for name in (*names, "SHA256SUMS"):
                (directory / name).write_bytes(("Controlled identity fixture: " + name).encode())
            envelope = {
                "report": identity(report),
                "verification": identity(verification),
                "sources": sources,
            }
            with (
                patch("dev._records.git", return_value=b""),
                patch("dev._release_artifacts.verify_artifacts", return_value=[]) as verify,
            ):
                for selected in (
                    (names[0], names[0], names[0]),
                    names[:2],
                    (*names[:2], "SHA256SUMS"),
                ):
                    with self.subTest(selected=selected):
                        verify.reset_mock()
                        wrapper.write_text(
                            json.dumps(
                                {**envelope, "artifacts": [identity(directory / name) for name in selected]}
                            ),
                            encoding="utf-8",
                        )
                        with self.assertRaisesRegex(ValueError, "three current artifact identities"):
                            supplies(wrapper)
                        verify.assert_not_called()
                verify.reset_mock()
                rows = [identity(directory / name) for name in reversed(names)]
                wrapper.write_text(json.dumps({**envelope, "artifacts": rows}), encoding="utf-8")
                self.assertEqual(supplies(wrapper)["artifacts"], rows)
                verify.assert_called_once()
                self.assertEqual(verify.call_args.args[0].artifacts, names)

    def test_revocation_probe_preserves_nonpermission_export_errors(self) -> None:
        export = Library.export
        replaced: list[FairyError] = []
        for code in ("deadline", "source_unavailable", "integrity_failure"):

            def interrupted(
                library: Library,
                decision: dict[str, Any],
                context: SharingContext | None = None,
                *,
                failure_code: str = code,
            ) -> bytes:
                try:
                    return export(library, decision, context)
                except FairyError as error:
                    if error.code != "permission":
                        raise
                    failure = FairyError(failure_code, "Controlled post-revocation export error")
                    replaced.append(failure)
                    raise failure from error

            with (
                self.subTest(code=code),
                tempfile.TemporaryDirectory() as temporary,
                patch.object(Library, "export", interrupted),
            ):
                before = len(replaced)
                with self.assertRaises(FairyError) as caught:
                    combined(Path(temporary))
                self.assertEqual(caught.exception.code, code)
                self.assertEqual(len(replaced) - before, 1)
                self.assertIs(caught.exception, replaced[-1])

    def test_missing_browser_supply_is_incomplete_before_task_effects(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            root, output = base / "fixtures", base / "result.json"
            status = main(
                [
                    "--python",
                    sys.executable,
                    "--root",
                    str(root),
                    "--out",
                    str(output),
                    "--browser-report",
                    str(base / "missing.json"),
                ]
            )
            self.assertEqual(status, 2)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["status"], "incomplete")
            self.assertFalse(root.exists())

    def test_existing_fixture_is_preserved_instead_of_reset(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            root = base / "fixtures"
            root.mkdir()
            marker = root / "marker"
            marker.write_bytes(b"Original unrelated data")
            with self.assertRaises(FileExistsError):
                main(
                    [
                        "--python",
                        sys.executable,
                        "--root",
                        str(root),
                        "--out",
                        str(base / "result.json"),
                        "--browser-report",
                        str(base / "missing.json"),
                    ]
                )
            self.assertEqual(marker.read_bytes(), b"Original unrelated data")

    def test_bound_browser_bytes_are_verified_before_status_claims(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            report = base / "browser.json"
            report.write_text('{"status":"passed"}', encoding="utf-8")
            row = identity(report)
            report.write_text('{"status":"failed"}', encoding="utf-8")
            wrapper = base / "wrapper.json"
            wrapper.write_text(json.dumps({"report": row}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "identity changed"):
                supplies(wrapper)
