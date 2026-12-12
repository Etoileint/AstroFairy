from __future__ import annotations
import json
import sys
from pathlib import Path
project = Path.cwd()
image = project / ".evaluation/kernel-process/afkg-disclosure-s1-next/verifier-r1/source-image-v3"
sys.path[:0] = [str(image), str(image / "skills/fairy/scripts")]
from astrofairy._contracts import canonical, parse_json
from astrofairy._errors import FairyError
from astrofairy._graph import GraphRead
from astrofairy.tests.test_process_disclosure import DisclosureMechanismTests

fixture = DisclosureMechanismTests("test_fixed_task_grant_cannot_read_disclosure_or_its_input")
fixture.setUp()
results = []
try:
    offer = parse_json(fixture.workshop.store.get(fixture.offer).decode())
    offer["purpose"] = "PRIVATE_OFFER_BEFORE_TASK_MARKER"
    fixture.offer = fixture.workshop.store.put(canonical(offer))
    command = fixture.command("private-before-task")
    command["text"] = "PRIVATE_ORIGINAL_BEFORE_TASK_MARKER"
    decision = fixture.admit(command)
    task = fixture.workshop.start("Synthetic task after private Library history")
    history = fixture.workshop.store.graph()
    created = next(row["ref"] for row in history.records() if row["kind"] == "task.created" and row["owner"].get("id") == task)
    refs = {"control": decision, "original": {**decision, "key": "input"}, "offer": {**decision, "key": "offer"}}
    with GraphRead.open(fixture.home, task=task) as reader:
        full_cut = reader.query({"kind": "record", "ref": created})["cut"]
        results.append({"mode": "task-cut", "value": full_cut})
        for label, ref in refs.items():
            operations = [
                ("birth-resolve", lambda ref=ref: reader.resolve(ref)),
                ("full-resolve", lambda ref=ref: reader.resolve(ref, cut=full_cut)),
                ("record-query", lambda ref=ref: reader.query({"kind": "record", "ref": ref})),
            ]
            for mode, operation in operations:
                try:
                    value = operation()
                except FairyError as error:
                    results.append({"record": label, "mode": mode, "outcome": "rejected", "code": error.code})
                else:
                    results.append({"record": label, "mode": mode, "outcome": "ACCEPTED", "value": value})
        for query in [{"kind": "issues"}, {"kind": "neighborhood", "roots": [created], "depth": 4}]:
            try:
                frame = reader.query(query)
            except FairyError as error:
                results.append({"mode": "task-query", "query": query, "outcome": "rejected", "code": error.code})
            else:
                results.append({"mode": "task-query", "query": query, "outcome": "accepted", "private_nodes": [node for node in frame["nodes"] if node.get("owner", {}).get("type") == "library"], "frame": frame})
    print(json.dumps({"prompt_source": "Parent supplied opposite-order coverage hint; own independently executed real fixture/API observations, not a clean extra wave", "order": "private disclosure/original/Offer committed, then Task created", "task": task, "private_refs": refs, "results": results}, indent=2))
finally:
    fixture.doCleanups()
