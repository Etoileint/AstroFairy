from __future__ import annotations
import hashlib
import json
import os
import runpy
import sys
import tempfile
from pathlib import Path

project = Path.cwd()
work = project / ".evaluation/kernel-process/afkg-disclosure-s1-next/verifier-r1"
evidence = project / "docs/plans/2026-12-kernel-process-upgrade/evidence/disclosure-s1/verifier-r1"
image = work / "source-image-v3"
runtime = image / "skills/fairy/scripts"
targets = {name: ("skills/fairy/scripts/astrofairy/tests", "skills/fairy/scripts", filename) for name, filename in [
    ("graph", "test_process_graph.py"), ("graph_read", "test_process_graph_read.py"), ("maintenance", "test_maintenance.py"),
    ("disclosure", "test_process_disclosure.py"), ("contracts", "test_process_contracts.py")]}
targets["workflow"] = ("dev/tests", ".", "test_process_workflow.py")
name = sys.argv[1]
label = sys.argv[2] if len(sys.argv) > 2 else name
for row in json.loads((evidence / "source-image-v3.json").read_text())["files"]:
    assert hashlib.sha256((project / row["image_path"]).read_bytes()).hexdigest() == row["sha256"]
assert os.environ["ORT_DISABLE_TELEMETRY"] == "1"
assert Path(tempfile.gettempdir()).is_relative_to(work)
assert not list(image.rglob("__pycache__"))
sys.path[:0] = [str(image), str(runtime)]
os.environ["PYTHONPATH"] = os.pathsep.join([str(image), str(runtime)])
args = [str(image / path) for path in targets[name][:2]] + [targets[name][2]]
sys.argv = ["dev.run_tests", *args]
status = 0
try:
    runpy.run_module("dev.run_tests", run_name="__main__")
except SystemExit as exc:
    status = exc.code if isinstance(exc.code, int) else 1
finally:
    origins = []
    for key, module in sorted(sys.modules.items()):
        if key.startswith(("astrofairy", "dev")) and (filename := getattr(module, "__file__", None)):
            path = Path(filename)
            assert path.is_relative_to(image), (key, "unexpected source provider")
            origins.append({"module": key, "path": str(path.relative_to(project)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    record = {"target": name, "native_entry": "dev.run_tests", "native_args": [str(Path(path).relative_to(project)) for path in args[:2]] + args[2:], "exit": status, "actual_imports": origins, "temp_root": str(Path(tempfile.gettempdir()).relative_to(project)), "source_image_has_pycache": bool(list(image.rglob("__pycache__"))), "ORT_DISABLE_TELEMETRY": os.environ["ORT_DISABLE_TELEMETRY"], "limit": "Python coordinator source origins, not full native syscall/ambient audit. No shared WorkshopTest fixture intentionally collected."}
    with (evidence / (label + "-origins.json")).open("x") as stream:
        stream.write(json.dumps(record, indent=2) + "\n")
raise SystemExit(status)
