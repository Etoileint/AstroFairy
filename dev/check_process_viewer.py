from __future__ import annotations

import argparse
import http.client
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit


def _request(port: int, token: str) -> dict[str, Any]:
    from astrofairy._contracts import canonical  # noqa: PLC0415 - execute only in the selected candidate interpreter.

    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    try:
        connection.request(
            "GET",
            "/v1/frame?" + urlencode({"q": canonical({"kind": "issues"}).decode()}),
            headers={"Authorization": "Bearer " + token},
        )
        response = connection.getresponse()
        raw = response.read()
        if response.status != 200:
            raise ValueError("A measured reader failed its actual request")
        return json.loads(raw)
    finally:
        connection.close()


def _finish(descriptor: dict[str, Any], process: subprocess.Popen[bytes]) -> dict[str, Any]:
    from astrofairy._errors import FairyError  # noqa: PLC0415
    from astrofairy._viewer_runtime import _control  # noqa: PLC0415

    result: dict[str, Any] = {"shutdown_unconfirmed": False}
    try:
        _control(descriptor, "/control/stop")
        result["acknowledgement"] = "verified"
    except (FairyError, OSError, http.client.HTTPException):
        result["acknowledgement"] = "unknown; no automatic replay"
    try:
        result["actual_child_exit"] = process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        result["shutdown_unconfirmed"] = True
        result["actual_child_exit"] = None
        result["signal_sent"] = False
    return result


def _descriptor(home: Path) -> dict[str, Any]:
    from astrofairy._viewer_runtime import _Runtime  # noqa: PLC0415

    runtime = _Runtime(home)
    try:
        value = runtime.read()
        if value is None:
            raise ValueError("The real viewer descriptor is unavailable")
        return value
    finally:
        runtime.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Bounded local viewer/browser check; prepared tools only")
    parser.add_argument("--python", required=True, type=Path)
    parser.add_argument("--browser-python", required=True, type=Path)
    parser.add_argument("--browser-cache", required=True, type=Path)
    parser.add_argument("--home", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    arguments = parser.parse_args()
    if arguments.python.absolute() != Path(sys.executable).absolute():
        environment = dict(os.environ)
        environment.update(ORT_DISABLE_TELEMETRY="1", PYTHONDONTWRITEBYTECODE="1")
        child = subprocess.run(
            [str(arguments.python), "-B", __file__, *sys.argv[1:]], env=environment, timeout=600, check=False
        )
        raise SystemExit(child.returncode)
    if sys.platform != "linux":
        parser.error("The browser check requires a prepared Linux environment")
    import resource  # noqa: PLC0415 - only the prepared Linux browser run measures resources.

    from astrofairy import GraphRead, ViewerHost, Workshop  # noqa: PLC0415
    from astrofairy._contracts import canonical, digest  # noqa: PLC0415
    from astrofairy._viewer_runtime import _control, _spawn, present  # noqa: PLC0415

    browsers = list(arguments.browser_cache.glob("chromium_headless_shell-*/chrome-linux/headless_shell"))
    if len(browsers) != 1 or not arguments.browser_python.is_file():
        parser.error("Supply exactly one verified prepared headless browser and the explicit browser tool")
    root = arguments.out.absolute()
    home = arguments.home.absolute()
    if os.path.lexists(home):
        parser.error("The synthetic home must be new")
    root.mkdir(mode=0o700, parents=False, exist_ok=False)
    (root / "tmp").mkdir(mode=0o700)
    result: dict[str, Any] = {
        "format": 1,
        "start_UTC": datetime.now(UTC).isoformat(),
        "scope": "Synthetic controlled host, real SDK/HTTP/browser; no human understanding/SLO claim",
    }
    with Workshop(home) as workshop:
        task = workshop.start(
            '<img id="injected-viewer-node" src=x onerror="alert(1)"> Inspect sources',
            spec={
                "goal": "Check independently recorded sources",
                "criteria": [{"id": "faithful", "description": "Preserve original facts", "origin": "user"}],
            },
        )
        state = workshop.state(task)
        workshop.submit(
            task,
            {
                "op": "plan",
                "expected_agreement": state.agreement,
                "base_plan": None,
                "reason": "Inspect two sources before delivery",
                "intents": [{"key": key, "intention": "Inspect " + key} for key in ("a", "b", "c")],
                "order": ["a", "b", "c"],
                "dependencies": [{"after": "c", "before": "a"}, {"after": "c", "before": "b"}],
            },
        )
        before = workshop.state(task)
        with GraphRead.open(home, task=task) as reader:
            frame_before = reader.query({"kind": "issues"})
        old = {item["key"]: item["ref"] for item in before.plan["intents"]}
        workshop.submit(
            task,
            {
                "op": "plan.patch",
                "expected_agreement": before.agreement,
                "base_plan": before.plan["ref"],
                "reason": "Correct only source b",
                "upsert": [{"key": "b", "intention": "Inspect corrected b", "revises": old["b"]}],
            },
        )
        after = workshop.state(task)
        new = {item["key"]: item["ref"] for item in after.plan["intents"]}
        if old["a"] != new["a"] or old["c"] != new["c"] or old["b"] == new["b"]:
            raise AssertionError("Local rework did not preserve the selected unchanged intents")
        with GraphRead.open(home, task=task) as reader:
            frame_after = reader.query({"kind": "issues"})
            if reader.query({"kind": "issues"}, cut=frame_before["cut"]) != frame_before:
                raise AssertionError("Historical frame changed after local rework")
        result["local_rework"] = {
            "scenarios": 1,
            "before_cut": frame_before["cut"],
            "after_cut": frame_after["cut"],
            "reused_keys": ["a", "c"],
            "replaced_keys": ["b"],
            "historical_frame_unchanged": True,
        }
        expected_codes = sorted({issue["code"] for issue in after.mechanical_issues()})
        graph_codes = sorted({i["code"] for node in frame_after["nodes"] for i in node["indications"]})
        if graph_codes != expected_codes:
            raise AssertionError("Graph indications differ from the same-cut pure Task issue result")
        result["issue_location"] = {
            "scenarios": 1,
            "cut": frame_after["cut"],
            "codes": graph_codes,
            "graph_nodes_scanned": len(frame_after["nodes"]),
            "text_bytes": len(canonical(frame_after)),
            "result": "Same mechanical issues localized; no human timing or preference measured",
        }
    before_bytes = (home / "workshop.sqlite3").read_bytes()
    urls: list[str] = []
    processes: list[subprocess.Popen[bytes]] = []
    host = ViewerHost(lambda _home, _action: nullcontext(), urls.append)

    def observed_spawn(*args: Any, **kwargs: Any) -> subprocess.Popen[bytes]:
        process = _spawn(*args, **kwargs)
        processes.append(process)
        return process

    descriptor = None
    try:
        child_baseline = resource.getrusage(resource.RUSAGE_CHILDREN)
        with patch("astrofairy._viewer_runtime._spawn", side_effect=observed_spawn):
            result["reader_viewer"] = present(home, task, host=host)
        descriptor = _descriptor(home)
        token = parse_qs(urlsplit(urls[-1]).fragment)["token"][0]
        registrations = [{"token": token}]
        registrations.extend(
            _control(descriptor, "/control/register", {"instance": descriptor["instance"], "task": task})
            for _ in range(31)
        )
        start = time.monotonic()
        usage = resource.getrusage(resource.RUSAGE_SELF)
        with ThreadPoolExecutor(max_workers=4) as pool:
            frames = list(
                pool.map(
                    lambda registration: _request(descriptor["port"], registration["token"]), registrations
                )
            )
        end_usage = resource.getrusage(resource.RUSAGE_SELF)
        result["readers"] = {
            "registered_clients": 32,
            "concurrent_requests": 4,
            "actual_requests": len(frames),
            "seconds": time.monotonic() - start,
            "parent_cpu_seconds": end_usage.ru_utime + end_usage.ru_stime - usage.ru_utime - usage.ru_stime,
            "parent_maxrss_native_units": end_usage.ru_maxrss,
            "same_cut": all(frame["cut"] == frame_after["cut"] for frame in frames),
            "limits": "One bounded case; measurements are not throughput or scheduling guarantees",
        }
        result["reader_stop"] = _finish(descriptor, processes[-1])
        descriptor = None
        children = resource.getrusage(resource.RUSAGE_CHILDREN)
        result["readers"].update(
            viewer_instance_cpu_seconds=children.ru_utime
            + children.ru_stime
            - child_baseline.ru_utime
            - child_baseline.ru_stime,
            viewer_maxrss_native_units=children.ru_maxrss,
            cost_scope="Single spawned viewer lifetime: launch, registration, reads and stop",
        )
        if result["reader_stop"]["shutdown_unconfirmed"]:
            raise AssertionError("The measured viewer did not close within its bound")
        with patch("astrofairy._viewer_runtime._spawn", side_effect=observed_spawn):
            result["browser_viewer"] = present(home, task, host=host)
        descriptor = _descriptor(home)
        parameters = {
            "url": urls[-1],
            "browser": str(browsers[0].absolute()),
            "vendor": str(Path("skills/fairy/scripts/astrofairy/viewer_static/cytoscape.min.js").absolute()),
        }
        private = root / "browser-parameters.json"
        fd = os.open(private, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(canonical(parameters))
        environment = dict(os.environ)
        environment.update(
            ORT_DISABLE_TELEMETRY="1",
            PYTHONDONTWRITEBYTECODE="1",
            TMPDIR=str(root / "tmp"),
            PLAYWRIGHT_BROWSERS_PATH=str(arguments.browser_cache.absolute()),
        )
        argv = [
            str(arguments.browser_python),
            "-B",
            "dev/_process_viewer_browser.py",
            "--out",
            str(root / "browser"),
        ]
        child = subprocess.run(
            argv, input=canonical(parameters), env=environment, capture_output=True, timeout=120, check=False
        )
        (root / "browser.stdout").write_bytes(child.stdout)
        (root / "browser.stderr").write_bytes(child.stderr)
        result["browser_process"] = {
            "argv": argv,
            "exit": child.returncode,
            "stdout_sha256": digest(child.stdout),
            "stderr_sha256": digest(child.stderr),
            "private_stdin": {"bytes": len(canonical(parameters)), "sha256": digest(canonical(parameters))},
        }
        if child.returncode != 0:
            raise ValueError("Actual browser checks failed; preserve private streams and source bindings")
        result["browser"] = json.loads((root / "browser/result.json").read_text(encoding="utf-8"))
        result["main_source_unchanged"] = before_bytes == (home / "workshop.sqlite3").read_bytes()
        if not result["main_source_unchanged"]:
            raise AssertionError("The read-only viewer changed main graph facts")
        result["status"] = "passed"
    finally:
        if descriptor is not None:
            result["browser_stop"] = _finish(descriptor, processes[-1])
            if result["browser_stop"]["shutdown_unconfirmed"]:
                result["status"] = "failed"
        result.setdefault("status", "failed")
        result["end_UTC"] = datetime.now(UTC).isoformat()
        (root / "result.json").write_bytes(canonical(result) + b"\n")
    if result["status"] != "passed":
        raise ValueError("The bounded viewer check did not complete")
    print("Real local viewer/browser check completed; inspect the bounded result artifact")


if __name__ == "__main__":
    main()
