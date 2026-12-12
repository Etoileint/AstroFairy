"""Temporary diagnostic driver; does not alter installed product source."""

from __future__ import annotations

import argparse
import functools
import hashlib
import importlib
import json
import os
import platform
import subprocess
import sys
import traceback
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = "b31b1cc5266178f43785dc157538d72757863100"


def new_output(path: Path) -> Path:
    output = path.resolve()
    if not output.is_relative_to(ROOT / ".evaluation"):
        raise ValueError("Diagnostic outputs belong under this checkout's .evaluation directory")
    output.mkdir(parents=True, exist_ok=False)
    return output


def emit(record: dict[str, Any]) -> None:
    print("AF_ROOT_PROBE " + json.dumps(record, ensure_ascii=True), file=sys.stderr, flush=True)


def error_record(exc: BaseException) -> dict[str, Any]:
    result: dict[str, Any] = {"type": type(exc).__name__, "message": str(exc)}
    for field in ("errno", "winerror", "filename", "filename2"):
        value = getattr(exc, field, None)
        if value is not None:
            result[field] = str(value) if isinstance(value, os.PathLike) else value
            if field.startswith("filename"):
                result[field + "_length"] = len(str(value))
    return result


def child(launcher: Path, home: str, task: str) -> int:
    sys.path.insert(0, str(launcher.resolve().parent))
    delivery = importlib.import_module("astrofairy._delivery")
    runtime = importlib.import_module("astrofairy._runtime")
    cli = importlib.import_module("astrofairy._cli")

    recording = False

    def temporary_event(event: str, arguments: tuple[Any, ...]) -> None:
        if recording and event == "tempfile.mkstemp":
            path = os.fsdecode(arguments[0])
            emit(
                {
                    "phase": "mkstemp",
                    "event": "audit",
                    "path": path,
                    "length": len(path),
                    "utf16_units": len(path.encode("utf-16-le", errors="surrogatepass")) // 2,
                }
            )

    sys.addaudithook(temporary_event)

    def trace_call(name: str, function: Any) -> Any:
        @functools.wraps(function)
        def traced(*args: Any, **kwargs: Any) -> Any:
            paths = [{"path": str(arg), "length": len(str(arg))} for arg in args if isinstance(arg, Path)]
            emit({"phase": name, "event": "enter", "paths": paths})
            try:
                value = function(*args, **kwargs)
            except BaseException as exc:
                emit({"phase": name, "event": "error", **error_record(exc)})
                traceback.print_exception(exc, file=sys.stderr)
                raise
            emit({"phase": name, "event": "return"})
            return value

        return traced

    for name in (
        "_delivery_root",
        "_file_lock",
        "_deliver_locked",
        "_require_plain_directory",
        "_build_staging",
        "_write_bagit_1",
        "_private_tree",
        "_verify",
        "_publish_repair",
    ):
        setattr(delivery, name, trace_call(name, getattr(delivery, name)))
    recording = True
    try:
        with patch.object(runtime, "deliver_bag", trace_call("deliver", delivery.deliver)):
            return int(cli.main(["--home", home, "submit", task]))
    finally:
        recording = False


def installation(args: argparse.Namespace) -> int:
    sys.path.insert(0, str(ROOT / "dev"))
    ci = importlib.import_module("check_installation")

    output = new_output(args.logs)
    original = ci.run
    calls: list[dict[str, Any]] = []

    def run(arguments: list[str], directory: Path, env: dict[str, str], data: Any = None) -> Any:
        if data is None or data.get("op") != "close":
            return original(arguments, directory, env, data)
        python, _isolated, _bytecode, launcher, _flag, home, _submit, task = arguments
        command = [python, "-I", "-B", str(Path(__file__).resolve()), "child", launcher, home, task]
        record: dict[str, Any] = {
            "argv": command,
            "cwd": str(directory),
            "state": "launch_attempt",
            "exit_code": None,
        }
        calls.append(record)

        def save() -> None:
            (output / "calls.json").write_text(json.dumps(calls, indent=2) + "\n", encoding="utf-8")

        save()
        try:
            # Stream original bytes to files so partial diagnostics survive timeout/interruption.
            with (
                (output / "close.stdout.txt").open("xb") as stdout,
                (output / "close.stderr.txt").open("xb") as stderr,
            ):
                done = subprocess.run(
                    command,
                    cwd=directory,
                    env=env,
                    stdout=stdout,
                    stderr=stderr,
                    input=json.dumps(data).encode("utf-8"),
                    timeout=120,
                    check=False,
                )
        except BaseException as exc:
            record.update(state="incomplete", exception=error_record(exc))
            save()
            raise
        record.update(state="completed", exit_code=done.returncode)
        save()
        if done.returncode:
            raise subprocess.CalledProcessError(done.returncode, command)
        return json.loads((output / "close.stdout.txt").read_bytes())

    sys.argv = [
        "check_installation.py",
        "--node",
        str(args.node),
        "--skills-cli",
        str(args.skills_cli),
        "--python",
        str(args.python),
        "--source",
        args.source,
        "--out",
        str(args.out),
    ]
    with patch.object(ci, "run", run), patch.object(ci, "AGENTS", ("github-copilot",)):
        ci.main()
    return 0


def cache(args: argparse.Namespace) -> int:
    huggingface_hub = importlib.import_module("huggingface_hub")
    hf_hub_download = huggingface_hub.hf_hub_download

    output = new_output(args.out)
    profile = json.loads((ROOT / "dev/model_profiles/multilingual-e5-large.json").read_text(encoding="utf-8"))
    # The task binds the runtime constants to Git; file identities are read from that runtime.
    sys.path.insert(0, str(ROOT / "skills/fairy/scripts"))
    search = importlib.import_module("astrofairy._search")

    def describe(path: Path) -> dict[str, Any]:
        return {
            "path": str(path),
            "symlink": path.is_symlink(),
            "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }

    kwargs = {
        "repo_id": search.MODEL_SOURCE,
        "revision": search.MODEL_REVISION,
        "filename": "config.json",
        "cache_dir": str(output / "cache"),
    }
    pointer = Path(hf_hub_download(**kwargs))
    before = describe(pointer)
    expected = search.MODEL_FILES["config.json"]
    if before["sha256"] != expected or before["bytes"] != search.MODEL_FILE_SIZES["config.json"]:
        raise ValueError("Fresh config does not match the locked model profile")
    result: dict[str, Any]
    if pointer.is_symlink():
        result = {
            "state": "unsupported_layout",
            "reason": "Native ordinary-file cache required",
            "before": before,
        }
    else:
        body = pointer.read_bytes()
        pointer.write_bytes(bytes([body[0] ^ 1]) + body[1:])
        corrupted = describe(pointer)
        recovered = Path(hf_hub_download(**kwargs, force_download=True))
        after = describe(recovered)
        files = [describe(path) for path in (output / "cache").rglob("*") if path.is_file()]
        result = {
            "state": "recovered" if after["sha256"] == expected else "not_recovered",
            "before": before,
            "corrupted": corrupted,
            "after": after,
            "files": files,
        }
    result.update(
        {
            "product": PRODUCT,
            "huggingface_hub": huggingface_hub.__version__,
            "profile": profile,
            "platform": platform.platform(),
            "python": sys.version,
            "HF_HUB_DISABLE_SYMLINKS": os.environ.get("HF_HUB_DISABLE_SYMLINKS"),
        }
    )
    (output / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"state": result["state"], "result": str(output / "result.json")}))
    return 0 if result["state"] == "recovered" else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    nested = modes.add_parser("child")
    nested.add_argument("launcher", type=Path)
    nested.add_argument("home")
    nested.add_argument("task")
    matrix = modes.add_parser("installation")
    matrix.add_argument("--node", type=Path, required=True)
    matrix.add_argument("--skills-cli", type=Path, required=True)
    matrix.add_argument("--python", type=Path, required=True)
    matrix.add_argument("--source", default="https://github.com/Etoileint/AstroFairy/tree/v0.1.0a3")
    matrix.add_argument("--out", type=Path, required=True)
    matrix.add_argument("--logs", type=Path, required=True)
    hub = modes.add_parser("cache")
    hub.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.mode == "child":
        return child(args.launcher, args.home, args.task)
    if args.mode == "installation":
        return installation(args)
    return cache(args)


if __name__ == "__main__":
    raise SystemExit(main())
