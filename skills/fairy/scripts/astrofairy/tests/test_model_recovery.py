from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any
from unittest import TestCase
from unittest.mock import patch

import huggingface_hub

from astrofairy import FairyError
from astrofairy._search import MODEL_REVISION, FastEmbedder
from astrofairy.tests._support import ROOT
from astrofairy.tests.test_search_preparation import SMALL, SMALL_HASHES, SMALL_SIZES


class ModelRecoveryTests(TestCase):
    def setUp(self) -> None:
        (ROOT / ".test-runs").mkdir(exist_ok=True)

    def prepared_fixture(self, root: Path) -> FastEmbedder:
        embedder = FastEmbedder(root)
        directory = embedder._snapshot_path()
        directory.mkdir(parents=True)
        for name, body in SMALL.items():
            (directory / name).write_bytes(body)
        return embedder

    def test_cached_model_rechecks_plain_members_and_declared_inputs(self) -> None:
        with (
            tempfile.TemporaryDirectory(dir=ROOT / ".test-runs") as temporary,
            patch.multiple("astrofairy._search", MODEL_FILES=SMALL_HASHES, MODEL_FILE_SIZES=SMALL_SIZES),
        ):
            root = Path(temporary)
            embedder = self.prepared_fixture(root)
            embedder.verify()
            directory = embedder._snapshot_path()
            (directory / "undeclared.json").write_bytes(b"not authorized")
            with self.assertRaises(FairyError) as caught:
                embedder.model_dir()
            self.assertEqual(caught.exception.details["state"], "unsafe_path")
            (directory / "undeclared.json").unlink()
            embedder.verify()
            member = directory / "config.json"
            info = member.stat()
            external = root / "external.json"
            external.write_bytes(member.read_bytes())
            os.utime(external, ns=(info.st_atime_ns, info.st_mtime_ns))
            member.unlink()
            try:
                member.symlink_to(external)
            except OSError as exc:
                if os.name == "nt" and getattr(exc, "winerror", None) == 1314:
                    self.skipTest("Native token cannot create file symbolic links")
                raise
            with self.assertRaises(FairyError) as caught:
                embedder.model_dir()
            self.assertEqual(caught.exception.details["state"], "unsafe_path")

    def test_cleanup_failure_does_not_replace_the_primary_integrity_error(self) -> None:
        with (
            tempfile.TemporaryDirectory(dir=ROOT / ".test-runs") as temporary,
            patch.multiple("astrofairy._search", MODEL_FILES=SMALL_HASHES, MODEL_FILE_SIZES=SMALL_SIZES),
        ):
            embedder = self.prepared_fixture(Path(temporary))
            (embedder._snapshot_path() / "config.json").write_bytes(b"corrupt")

            def bad_download(**kwargs: Any) -> str:
                path = Path(kwargs["local_dir"]) / kwargs["filename"]
                path.write_bytes(b"bad downloaded bytes")
                return str(path)

            with (
                patch("huggingface_hub.hf_hub_download", bad_download),
                patch("astrofairy._search.shutil.rmtree", side_effect=PermissionError("fixture cleanup")),
                self.assertRaisesRegex(FairyError, "does not match") as caught,
            ):
                embedder.prepare()
            self.assertEqual(caught.exception.details["file"], "config.json")
            self.assertEqual(caught.exception.details["cleanup"], "failed")
            self.assertEqual((embedder._snapshot_path() / "config.json").read_bytes(), b"corrupt")

    def test_partial_publication_retries_only_the_remaining_members(self) -> None:
        with (
            tempfile.TemporaryDirectory(dir=ROOT / ".test-runs") as temporary,
            patch.multiple("astrofairy._search", MODEL_FILES=SMALL_HASHES, MODEL_FILE_SIZES=SMALL_SIZES),
        ):
            embedder = FastEmbedder(Path(temporary))
            calls = []

            def download(**kwargs: Any) -> str:
                name = kwargs["filename"]
                self.assertTrue(kwargs["force_download"])
                calls.append(name)
                if len(calls) == 2:
                    raise OSError("interrupted fixture transport")
                path = Path(kwargs["local_dir"]) / name
                path.write_bytes(SMALL[name])
                return str(path)

            with patch("huggingface_hub.hf_hub_download", download):
                with self.assertRaises(FairyError):
                    embedder.prepare()
                self.assertIsNone(embedder._verified_dir)
                first = calls[0]
                retry = embedder.prepare()
            self.assertTrue(retry["downloaded"])
            self.assertNotIn(first, calls[2:])
            self.assertEqual(set(calls[2:]), set(SMALL) - {first})

    def test_regular_member_recovers_through_real_sdk_without_retransferring_valid_files(self) -> None:
        with (
            tempfile.TemporaryDirectory(dir=ROOT / ".test-runs") as temporary,
            patch.multiple("astrofairy._search", MODEL_FILES=SMALL_HASHES, MODEL_FILE_SIZES=SMALL_SIZES),
        ):
            embedder = FastEmbedder(Path(temporary))
            model = embedder._snapshot_path()
            model.mkdir(parents=True)
            for name, body in SMALL.items():
                (model / name).write_bytes(body)
            original = SMALL["config.json"]
            (model / "config.json").write_bytes(bytes([original[0] ^ 1]) + original[1:])
            preserved = {name: (model / name).stat().st_mtime_ns for name in SMALL if name != "config.json"}
            transfers = []

            def metadata(**kwargs: Any) -> tuple[Any, ...]:
                name = kwargs["filename"]
                return (
                    "https://fixture.invalid/" + name,
                    SMALL_HASHES[name],
                    MODEL_REVISION,
                    SMALL_SIZES[name],
                    None,
                    None,
                )

            def transport(**kwargs: Any) -> None:
                name = kwargs["filename"]
                transfers.append(name)
                kwargs["destination_path"].write_bytes(SMALL[name])

            def snapshot(**kwargs: Any) -> str:
                # Only the multi-file scheduling is reduced; retain the actual installed SDK cache logic.
                for name in kwargs["allow_patterns"]:
                    huggingface_hub.hf_hub_download(
                        repo_id=kwargs["repo_id"],
                        revision=kwargs["revision"],
                        filename=name,
                        cache_dir=kwargs["cache_dir"],
                        force_download=kwargs["force_download"],
                    )
                return str(model)

            with (
                patch("huggingface_hub.snapshot_download", snapshot),
                patch("huggingface_hub.file_download._get_metadata_or_catch_error", metadata),
                patch("huggingface_hub.file_download._download_to_tmp_and_move", transport),
                patch("huggingface_hub.file_download.are_symlinks_supported", return_value=False),
            ):
                result = embedder.prepare()
            self.assertTrue(result["downloaded"])
            self.assertEqual(transfers, ["config.json"])
            self.assertEqual((model / "config.json").read_bytes(), original)
            self.assertEqual(preserved, {name: (model / name).stat().st_mtime_ns for name in preserved})
            self.assertEqual(set(result["files"]), set(SMALL))
