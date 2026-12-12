# Public path projection of executed source; original exact executable bytes are bound in projection receipt and kept in the ignored own root. This projected listing was not executed.
from __future__ import annotations
from pathlib import Path
import subprocess
import os
import json
import hashlib
import datetime
import time
import re

project = Path.cwd()
P = Path("docs/plans/2026-12-kernel-process-upgrade")
evidence = P / "evidence/disclosure-s1/verifier-r1"
work = Path(".evaluation/kernel-process/afkg-disclosure-s1-next/verifier-r1")
python = ".evaluation/kernel-process/afkg-20261209/env/bin/python"
env = os.environ.copy()
env.update(TMPDIR=str(work / "tmp"), ORT_DISABLE_TELEMETRY="1", ASTROFAIRY_MODEL_CACHE=str(work / "model-cache"))
def render(raw):
    text = raw.decode("utf-8", errors="replace").replace(str(project), "<PROJECT_ROOT>")
    text = re.sub(r"<PROVIDER_PATH>>,]+", "<PROVIDER_PATH>", text)
    return re.sub(r"(File )\x22(/[^\x22]+)\x22", lambda match: match.group(1) + '"<STDLIB_OR_PROVIDER_PATH>"', text)
example = render(b'File "/usr/lib/example.py"\nFile "<PROVIDER_PATH>"\n')
assert "/usr/" not in example and "/home/" not in example
records = []
for target in ["graph", "graph_read", "maintenance", "disclosure", "contracts", "workflow"]:
    label = "graph-after-collector-repair" if target == "graph" else target
    argv = [python, "-B", str(evidence / "run_owner.py"), target, label]
    start = datetime.datetime.now(datetime.UTC).isoformat()
    clock = time.monotonic()
    result = subprocess.run(argv, env=env, capture_output=True, timeout=600, check=False)
    end = datetime.datetime.now(datetime.UTC).isoformat()
    for stream, raw in [("stdout", result.stdout), ("stderr", result.stderr)]:
        with (work / (label + "." + stream)).open("xb") as output:
            output.write(raw)
    record = {"target": target, "label": label, "argv": argv, "cwd": "AstroFairy", "input_sha256": "85ec1bb0d51be525891861f0d6d5af584241f56b37452d5bd57c6ca425c189e9", "source_image": "source-image.json matches all77 currentv2 source bytes; original source-image manifest identifies v1 code, carrier-only delta independently checked5445b7", "environment_overrides": {key: env[key] for key in ["TMPDIR", "ORT_DISABLE_TELEMETRY", "ASTROFAIRY_MODEL_CACHE"]}, "started_at_utc": start, "ended_at_utc": end, "elapsed_seconds": time.monotonic() - clock, "exit": result.returncode, "stdout_sha256": hashlib.sha256(result.stdout).hexdigest(), "stderr_sha256": hashlib.sha256(result.stderr).hexdigest(), "public_projection": "Project/provider/stdlib aliases; exact original bytes saved first in ignored own root", "origins": str(evidence / (label + "-origins.json"))}
    with (evidence / (label + "-run.json")).open("x") as output:
        output.write(json.dumps(record, indent=2) + "\n")
    for stream, raw in [("stdout", result.stdout), ("stderr", result.stderr)]:
        with (evidence / (label + "." + stream + ".txt")).open("x") as output:
            output.write(render(raw))
    records.append(record)
    print("SERIAL_OWNER_RESULT", json.dumps(record), flush=True)
    error_text = render(result.stderr)
    print("ACTUAL_NATIVE_SUMMARY", error_text[-2500:] if result.returncode else "\n".join(error_text.splitlines()[-5:]), flush=True)
    if result.returncode:
        print("STOP_AFTER_REAL_NONZERO; remaining targets not run", flush=True)
        break
print("FINISHED_TARGETS", [(row["target"], row["exit"]) for row in records], flush=True)
raise SystemExit(0 if len(records) == 6 and all(row["exit"] == 0 for row in records) else 1)
