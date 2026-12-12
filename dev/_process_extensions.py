from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def description_extension(root: Path) -> dict[str, Any]:
    import astrofairy  # noqa: PLC0415 - the selected candidate must be active before locating its package.

    package = Path(astrofairy.__file__).parent
    image = root / "description-source"
    image.mkdir()
    copied = image / "astrofairy"
    shutil.copytree(package, copied, ignore=shutil.ignore_patterns("tests", "__pycache__"))
    model = copied / "_process_model.json"
    original = model.read_bytes()
    value = json.loads(original)
    value["kinds"]["records"]["fixture.description"] = value["kinds"]["records"]["feedback"]
    model.write_text(json.dumps(value, sort_keys=True) + "\n", encoding="utf-8")
    changed_python = [
        str(p.relative_to(copied))
        for p in copied.rglob("*.py")
        if p.read_bytes() != (package / p.relative_to(copied)).read_bytes()
    ]
    if changed_python:
        raise RuntimeError("Description experiment changed mechanism code")
    program = r"""import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from astrofairy import GraphRead,Workshop
from astrofairy._graph import CommitAuthority,Owner,model_identity
from astrofairy._graph_batch import GraphBatch
from astrofairy._maintenance import backup_state,restore_state,audit_state
root=Path(sys.argv[2]);home=root/"description-home"
with Workshop(home) as workshop:
 task=workshop.start("Exercise a new inert descriptive kind")
 owner=Owner("task",task)
 def build(history):
  batch=GraphBatch(history,writes=(owner,))
  batch.add(owner,"description","fixture.description",{"kind":"context","text":"Explicit description only"})
  return batch.seal()
 commit=workshop.store.commit(build,authority=CommitAuthority(frozenset({"feedback"}),read_owners=frozenset(),write_owners=frozenset({owner})))
 ref=commit.reference("description").value()
with GraphRead.open(home,task=task) as reader:
 record=reader.resolve(ref);frame=reader.query({"kind":"record","ref":ref})
 assert record["kind"]=="fixture.description" and record["value"]["text"]=="Explicit description only"
 assert any(node["kind"]=="fixture.description" for node in frame["nodes"])
backup_state(home,root/"description-backup");restore_state(root/"description-backup",root/"description-restored")
audit_state(root/"description-restored")
print(json.dumps({"status":"passed","kind":record["kind"],"model":model_identity(),"record":ref,"projection":True,"typed_backup_restore":True}))
"""
    inputs = [
        {"path": str(p), "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        for p in sorted(copied.rglob("*"))
        if p.is_file()
    ]
    result = subprocess.run(
        [sys.executable, "-B", "-I", "-c", program, str(image.absolute()), str(root.absolute())],
        env=dict(os.environ, ORT_DISABLE_TELEMETRY="1", PYTHONDONTWRITEBYTECODE="1"),
        capture_output=True,
        check=False,
        timeout=120,
    )
    (root / "description.stdout").write_bytes(result.stdout)
    (root / "description.stderr").write_bytes(result.stderr)
    if result.returncode:
        raise RuntimeError("Description-only extension failed; inspect the preserved private streams")
    return {
        "result": json.loads(result.stdout),
        "source_inputs_before_use": inputs,
        "data_rows_added": 1,
        "python_mechanism_files_changed": changed_python,
        "original_model_sha256": hashlib.sha256(original).hexdigest(),
        "original_package_unchanged": (package / "_process_model.json").read_bytes() == original,
        "limits": (
            "One inert kind reuses existing feedback writer/value schema and default rendering; "
            "new authority or business meaning still needs explicit domain rules. "
            "Disposable trusted-data experiment, not a production model change."
        ),
    }
