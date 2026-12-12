from __future__ import annotations
import hashlib
import json
import os
import runpy
import sys
import tempfile
from pathlib import Path

project = Path.cwd()
work = project / ".evaluation/kernel-process/afkg-disclosure-20261210/verifier-r1"
evidence = project / "docs/plans/2026-12-kernel-process-upgrade/evidence/disclosure-s0/verifier-r1"
image = work / "source-image"
runtime = image / "skills/fairy/scripts"
targets = {
    "contracts": ("skills/fairy/scripts/astrofairy/tests", "skills/fairy/scripts", "test_process_contracts.py"),
    "disclosure": ("skills/fairy/scripts/astrofairy/tests", "skills/fairy/scripts", "test_process_disclosure.py"),
    "workflow": ("dev/tests", ".", "test_process_workflow.py"),
}
name = sys.argv[1]
label = sys.argv[2]
supplement = json.loads((evidence / "source-image-initializer-supplement.json").read_text())
inventory = json.loads((evidence / "source-image.json").read_text())
for row in inventory["files"] + supplement["files"]:
    assert hashlib.sha256((project / row["image_path"]).read_bytes()).hexdigest() == row["sha256"]
assert os.environ["ORT_DISABLE_TELEMETRY"] == "1"
assert Path(tempfile.gettempdir()).is_relative_to(work)
assert not list(image.rglob("__pycache__"))
sys.path[:0] = [str(image), str(runtime)]
os.environ["PYTHONPATH"] = os.pathsep.join([str(image), str(runtime)])
args = [str(image / relative) for relative in targets[name][:2]] + [targets[name][2]]
sys.argv = ["dev.run_tests", *args]
exit_code = 0
try:
    runpy.run_module("dev.run_tests", run_name="__main__")
except SystemExit as exc:
    exit_code = exc.code if isinstance(exc.code, int) else 1
finally:
    modules = []
    for key, module in sorted(sys.modules.items()):
        if key.startswith(("astrofairy", "dev")):
            filename = getattr(module, "__file__", None)
            if filename:
                path = Path(filename)
                assert path.is_relative_to(image), (key, "unexpected source provider")
                modules.append({"module": key, "path": str(path.relative_to(project)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    result = {"target": name, "native_entry": "dev.run_tests", "native_args": [str(Path(a).relative_to(project)) for a in args[:2]] + args[2:], "exit": exit_code, "actual_imports": modules, "TMPDIR": str(Path(tempfile.gettempdir()).relative_to(project)), "ORT_DISABLE_TELEMETRY": os.environ["ORT_DISABLE_TELEMETRY"], "source_image_has_pycache": bool(list(image.rglob("__pycache__"))), "limit": "Observer proves Python modules from the fresh exact source image for coordinator. CLI children use same image PYTHONPATH and -B as owner; not a native syscall/network/ambient audit."}
    (evidence / (label + "-origins.json")).write_text(json.dumps(result, indent=2) + "\n")
raise SystemExit(exit_code)
