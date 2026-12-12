from __future__ import annotations

import base64
import hashlib
import json
import re
import tarfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
STATIC = Path("skills/fairy/scripts/astrofairy/viewer_static")
SOURCES = Path("dev/viewer_sources")


def _hash(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _member(archive: tarfile.TarFile, name: str) -> bytes:
    stream = archive.extractfile(name)
    if stream is None:
        raise ValueError("Required upstream archive member is missing")
    with stream:
        return stream.read()


def expected_assets(root: Path) -> tuple[dict[str, bytes], list[dict[str, Any]]]:
    manifest = json.loads((root / SOURCES / "manifest.json").read_text(encoding="utf-8"))
    wheel, distribution = manifest["sources"]
    with tarfile.open(root / SOURCES / distribution["path"]) as archive:
        script = _member(archive, "package/dist/cytoscape.min.js")
        main_license = _member(archive, "package/LICENSE")
        package = json.loads(_member(archive, "package/package.json"))
    if package["name"] != "cytoscape" or distribution["path"] != f"cytoscape-{package['version']}.tgz":
        raise ValueError("Cytoscape upstream package identity is inconsistent")
    blocks = re.findall(rb"/\*[\s\S]*?\*/", script)
    with zipfile.ZipFile(root / SOURCES / wheel["path"]) as archive:
        metadata_name = next(name for name in archive.namelist() if name.endswith(".dist-info/METADATA"))
        metadata = BytesParser().parsebytes(archive.read(metadata_name))
        if metadata["Name"].lower() != "waitress":
            raise ValueError("Wrong upstream wheel identity")
        prefix = metadata_name.removesuffix("METADATA")
        license_bytes = archive.read(prefix + "LICENSE.txt")
        wasyncore = archive.read("waitress/wasyncore.py")
        header = wasyncore[: wasyncore.index(b'"""')]
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    if f"waitress=={metadata['Version']}" not in project["project"]["dependencies"]:
        raise ValueError("Runtime pin differs from the retained wheel")
    components = [
        ("Cytoscape main license", main_license),
        *[(f"Cytoscape embedded notice {i + 1}", block) for i, block in enumerate(blocks)],
        ("Waitress ZPL 2.1", license_bytes),
        ("Waitress wasyncore original header", header),
    ]
    notices = b"\n\n".join(title.encode("utf-8") + b"\n" + value for title, value in components) + b"\n"
    return (
        {"cytoscape.min.js": script, "THIRD_PARTY_NOTICES.txt": notices},
        [{"title": title, "sha256": _hash(value), "size": len(value)} for title, value in components],
    )


def check(root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    manifest = json.loads((root / SOURCES / "manifest.json").read_text(encoding="utf-8"))
    for row in manifest["sources"]:
        path = root / SOURCES / row["path"]
        if path.parent != root / SOURCES or path.is_symlink():
            raise ValueError("Upstream archive path must be a direct regular child")
        raw = path.read_bytes()
        if row["sha256"] != _hash(raw) or row["size"] != len(raw):
            errors.append("upstream archive byte identity differs: " + row["path"])
        metadata = json.loads((root / SOURCES / row["metadata"]).read_text(encoding="utf-8"))
        if row["path"].endswith(".whl"):
            published = next(item for item in metadata["urls"] if item["filename"] == row["path"])
            if published["digests"]["sha256"] != _hash(raw) or published["url"] != row["url"]:
                errors.append("official PyPI metadata differs from the selected archive")
        else:
            integrity = "sha512-" + base64.b64encode(hashlib.sha512(raw).digest()).decode("ascii")
            if metadata["dist"]["integrity"] != integrity or metadata["dist"]["tarball"] != row["url"]:
                errors.append("official npm integrity differs from the selected archive")
    expected, components = expected_assets(root)
    if components != manifest["notice_components"]:
        errors.append("upstream notice coverage differs from the reviewed component inventory")
    public = json.loads((root / STATIC / "manifest.json").read_text(encoding="utf-8"))
    if public != {"format": 1, "sources": manifest["sources"], "files": manifest["static"]}:
        errors.append("packaged provenance differs from the upstream inventory")
    for row in manifest["static"]:
        raw = (root / STATIC / row["path"]).read_bytes()
        if raw != expected[row["path"]] or row["sha256"] != _hash(raw) or row["size"] != len(raw):
            errors.append("static bytes or full notices differ: " + row["path"])
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    package_data = project["tool"]["setuptools"]["package-data"]["astrofairy"]
    required_data = {"_process_model.json"} | {
        "viewer_static/" + path.name for path in (root / STATIC).iterdir() if path.is_file()
    }
    if not required_data <= set(package_data) or any(
        any(character in name for character in "*?[")
        or not (root / "skills/fairy/scripts/astrofairy" / name).is_file()
        for name in package_data
    ):
        errors.append("package data omits process definitions or viewer assets")
    source_manifest = (root / "MANIFEST.in").read_text(encoding="utf-8")
    errors.extend(
        "source manifest omits " + suffix
        for suffix in ("*.js", "*.txt", "*.whl", "*.tgz", "*.html", "*.css")
        if suffix not in source_manifest
    )
    lock = (root / "skills/fairy/scripts/requirements-runtime.lock").read_text(encoding="utf-8")
    if manifest["sources"][0]["sha256"] not in lock:
        errors.append("runtime hash lock omits the retained Waitress wheel")
    return errors


def main() -> int:
    try:
        errors = check()
    except (OSError, ValueError, KeyError, StopIteration, tarfile.TarError, zipfile.BadZipFile):
        print("Process asset inventory is incomplete or malformed")
        return 1
    for error in errors:
        print(error)
    if not errors:
        print("Process assets: upstream archives, exact static bytes and full notices verified offline")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
