from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path
from typing import Any
from unittest.mock import patch

from astrofairy import _search
from astrofairy._paths import native_path

ROOT = Path(__file__).resolve().parents[1]


def fingerprint(path: Path) -> dict[str, Any]:
    with path.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"bytes": path.stat().st_size, "sha256": checksum}


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify real SDK recovery using a physical fixed-model copy")
    parser.add_argument("--source-model", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    output = args.out.resolve()
    if not output.is_relative_to(ROOT / ".evaluation"):
        parser.error("Keep validation output under this checkout's .evaluation directory")
    output = native_path(output)
    output.mkdir(parents=True, exist_ok=False)
    source = native_path(args.source_model.resolve())
    cache = output / "model-cache"
    embedder = _search.FastEmbedder(cache)
    directory = embedder._snapshot_path()  # noqa: SLF001 - explicit validation fixture, not a runtime migration.
    directory.mkdir(parents=True)
    origin = {}
    for name, expected in _search.MODEL_FILES.items():
        identity = fingerprint(source / name)
        if identity != {"bytes": _search.MODEL_FILE_SIZES[name], "sha256": expected}:
            raise ValueError("Source model member does not match the fixed declaration: " + name)
        origin[name] = identity
        shutil.copyfile(source / name, directory / name)
        (directory / name).chmod(0o600)
    before = embedder.verify()
    untouched = {name: (directory / name).stat().st_mtime_ns for name in origin if name != "config.json"}
    member = directory / "config.json"
    original = member.read_bytes()
    member.write_bytes(bytes([original[0] ^ 1]) + original[1:])
    corrupted = fingerprint(member)
    import huggingface_hub  # noqa: PLC0415 - explicit optional real-download validation.

    original_download = huggingface_hub.hf_hub_download
    calls = []

    def observed_download(**kwargs: Any) -> str:
        calls.append(
            {
                key: kwargs[key]
                for key in (
                    "repo_id",
                    "revision",
                    "filename",
                    "force_download",
                    "local_files_only",
                )
            }
        )
        return str(original_download(**kwargs))

    with patch.object(huggingface_hub, "hf_hub_download", observed_download):
        after = embedder.prepare()
    if [call["filename"] for call in calls] != ["config.json"] or not after["downloaded"]:
        raise ValueError("Recovery did not fetch exactly the damaged member")
    if untouched != {name: (directory / name).stat().st_mtime_ns for name in untouched}:
        raise ValueError("Recovery changed an already-valid model member")
    if {name: fingerprint(source / name) for name in origin} != origin:
        raise ValueError("Source model changed during validation")
    record = {
        "scope": "Physical fixed-model copy plus real SDK single-member recovery; not a full cold download",
        "source": str(args.source_model),
        "origin": origin,
        "cache": str(cache),
        "before": before,
        "corrupted": corrupted,
        "after": after,
        "calls": calls,
        "source_unchanged": True,
        "valid_members_reused": True,
    }
    (output / "result.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print("Fixed model recovered; only config.json downloaded; source and valid members unchanged.")


if __name__ == "__main__":
    main()
