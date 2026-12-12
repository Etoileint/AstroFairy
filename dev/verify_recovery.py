from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from astrofairy import GraphRead, Workshop
from astrofairy._maintenance import audit_state, backup_state, restore_state

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dev._process_fixtures import finish, produce, publish, ready  # noqa: E402 - standalone development entry resolves its own package.


def _build(source: Path) -> dict[str, Any]:
    expected = {}
    with Workshop(source) as workshop:
        for index in range(2):
            task = workshop.start("Preserve exact retained delivery snapshots")
            ready(workshop, task)
            first = produce(workshop, task, "First version", "report.md")
            publish(workshop, task, [first])
            second = produce(workshop, task, "Second version", "report.md")
            nested = produce(workshop, task, "Nested data", "data/nested.txt")
            publish(workshop, task, [second, nested])
            delivery = finish(workshop, task)
            expected[task] = {
                "snapshots": [item["ref"] for item in workshop.state(task).snapshots],
                "files": {name: Path(path).read_bytes() for name, path in delivery["files"].items()},
                "index": index,
            }
        ref = workshop.library.propose(
            {
                "name": "recovery-guide",
                "scope": "personal",
                "kind": "guide",
                "summary": "Preserve exact recorded source bytes",
                "tags": ["recovery"],
                "content": "Use original snapshot identities during recovery.",
                "evidence": [
                    {
                        "id": "fixture",
                        "type": "external",
                        "source": "Controlled recovery fixture",
                        "note": "Not a human validation claim",
                    }
                ],
            }
        )
        validation = workshop.validation_task(ref)
        ready(workshop, validation)
        finish(workshop, validation, "asset-fitness")
        workshop.library.adopt(ref, validation, "stable")
        return {
            "expected": expected,
            "asset": ref,
            "validation": validation,
            "store": workshop.store.store_id,
        }


def verify(root: Path) -> dict[str, Any]:
    root.mkdir(parents=True, exist_ok=False)
    source, backup, restored = (root / name for name in ("source", "backup", "restored"))
    built = _build(source)
    before = audit_state(source)
    backup_result = backup_state(source, backup)
    restored_result = restore_state(backup, restored)
    after = audit_state(restored)
    checked = []
    with Workshop(restored) as workshop:
        if workshop.store.store_id != built["store"]:
            raise RuntimeError("Recovery changed the declared store identity")
        for task, expected in built["expected"].items():
            state = workshop.state(task)
            delivery = workshop.deliver(task)
            files = {name: Path(path).read_bytes() for name, path in delivery["files"].items()}
            if [item["ref"] for item in state.snapshots] != expected["snapshots"] or files != expected[
                "files"
            ]:
                raise RuntimeError("Recovery changed original retained snapshots or delivered bytes")
            with GraphRead.open(restored, task=task) as reader:
                if reader.task_view().context != state.context:
                    raise RuntimeError("Recovered graph and task projection disagree")
            checked.append({"task": task, "snapshots": len(state.snapshots), "files": sorted(files)})
        if workshop.library.status(built["asset"]) != "stable":
            raise RuntimeError("Recovery changed the validated asset quality")
    return {
        "format": 1,
        "status": "passed",
        "before": before,
        "backup": backup_result,
        "restored": restored_result,
        "after": after,
        "tasks": checked,
        "asset": built["asset"],
        "validation": built["validation"],
        "limits": "New synthetic homes; actual typed recovery, no model or native-agent session.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify current typed backup and exact retained delivery recovery"
    )
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args(argv)
    if arguments.out.exists() or arguments.root.exists():
        raise FileExistsError("Recovery requires new fixture and result paths")
    result = verify(arguments.root)
    arguments.out.parent.mkdir(parents=True, exist_ok=True)
    with arguments.out.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print("Typed recovery completed; inspect the bound result artifact")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
