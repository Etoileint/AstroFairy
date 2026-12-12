from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from importlib.metadata import version
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "dev/vendor/bagit-1.9.0"


def patched_source(destination: Path, manifest: dict[str, Any]) -> Path:
    source = manifest["source"]
    archive = VENDOR / source["file"]
    if hashlib.sha256(archive.read_bytes()).hexdigest() != source["sha256"]:
        raise ValueError("Upstream source does not match its frozen identity")
    with tarfile.open(archive) as bundle:
        bundle.extractall(destination, filter="data")
    directory = destination / str(source["file"]).removesuffix(".tar.gz")
    patch = VENDOR / manifest["patch"]["file"]
    if hashlib.sha256(patch.read_bytes()).hexdigest() != manifest["patch"]["sha256"]:
        raise ValueError("Vendor patch does not match its identity")
    git = shutil.which("git")
    if git is None:
        raise FileNotFoundError("Git is required to apply the checked vendor patch")
    git_env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    git_env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    subprocess.run([git, "init", "--quiet", "--template=", str(directory)], env=git_env, check=True)
    for options in (["--check"], []):
        subprocess.run(
            [git, "-c", "core.autocrlf=false", "-C", str(directory), "apply", *options, str(patch)],
            env=git_env,
            check=True,
        )
    actual = hashlib.sha256((directory / "bagit.py").read_bytes()).hexdigest()
    if actual != manifest["patch"]["module_sha256"]:
        raise ValueError("Patched module does not match its identity")
    return directory


def runtime_identity(manifest: dict[str, Any]) -> bytes:
    return (
        json.dumps(
            {
                "format": 1,
                "package": manifest["package"],
                "version": manifest["version"],
                "wheel_sha256": manifest["output"]["sha256"],
            },
            indent=2,
        )
        + "\n"
    ).encode("utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Rebuild the checked standards correction from frozen source"
    )
    parser.add_argument("--build", action="store_true", required=True)
    parser.parse_args()
    manifest = json.loads((VENDOR / "manifest.json").read_text(encoding="utf-8"))
    for package, expected in manifest["build"].items():
        if package in {"command", "environment"}:
            continue
        observed = ".".join(map(str, sys.version_info[:3])) if package == "python" else version(package)
        if observed != expected:
            raise ValueError(f"Vendor build requires its recorded {package} version")
    temporary_root = ROOT / ".test-runs"
    temporary_root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=temporary_root, prefix="vendor-build-") as temporary:
        directory = Path(temporary)
        source = patched_source(directory, manifest)
        output = directory / "wheels"
        subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "pip",
                "wheel",
                "--no-cache-dir",
                "--no-deps",
                "--no-build-isolation",
                "--no-index",
                "--wheel-dir",
                str(output),
                str(source),
            ],
            env={
                **{key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
                **manifest["build"]["environment"],
            },
            check=True,
        )
        wheels = list(output.glob("*.whl"))
        if len(wheels) != 1 or wheels[0].name != manifest["output"]["file"]:
            raise ValueError("Unexpected vendor build output")
        body = wheels[0].read_bytes()
        manifest["output"].update(bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
        shutil.copyfile(wheels[0], VENDOR / wheels[0].name)
        shutil.copyfile(wheels[0], ROOT / "skills/fairy/scripts/wheels" / wheels[0].name)
    (VENDOR / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (ROOT / "skills/fairy/scripts/astrofairy/_delivery_dependency.json").write_bytes(
        runtime_identity(manifest)
    )
    lock = (
        "# Generated from dev/vendor/bagit-1.9.0/manifest.json by dev/build_vendor.py.\n"
        "# Install offline with --require-hashes and --find-links scripts/wheels.\n"
        f"bagit=={manifest['version']} \\\n    --hash=sha256:{manifest['output']['sha256']}\n"
    )
    (ROOT / "skills/fairy/scripts/requirements-delivery.lock").write_text(lock, encoding="utf-8")
    print("Built checked vendor:", manifest["output"])


if __name__ == "__main__":
    main()
