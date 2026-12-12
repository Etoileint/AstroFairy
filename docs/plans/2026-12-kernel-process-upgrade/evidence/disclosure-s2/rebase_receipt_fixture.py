from __future__ import annotations

import base64
import hashlib
import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from astrofairy._graph import model_identity


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def main() -> None:
    evidence = Path("docs/plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2")
    assert (evidence / "recorder-entry-receipt.json").is_file()
    fixtures = Path("skills/fairy/scripts/astrofairy/tests/fixtures")
    parent = fixtures / "receipt-projection-3-v3.json"
    target = fixtures / "receipt-projection-3-v4.json"
    assert not target.exists()
    original_bytes = parent.read_bytes()
    original = json.loads(original_bytes)
    current_model = model_identity()
    previous_model = original["receipt"]["body"]["cut"]["model"]
    assert current_model != previous_model
    commits: dict[str, str] = {}
    commit_map: dict[str, str] = {}
    blob_map: dict[str, str] = {}
    content = dict(original["content"])

    def raw_input(old: str) -> str:
        if old not in blob_map:
            raw = base64.b64decode(original["content"][old], validate=True)
            command = json.loads(raw)
            assert command["op"] == "answer" and canonical(command) == raw
            changed = canonical(rebind(command))
            identity = digest(changed)
            blob_map[old] = identity
            del content[old]
            content[identity] = base64.b64encode(changed).decode("ascii")
        return blob_map[old]

    def rebind(value: Any) -> Any:
        if isinstance(value, list):
            return [rebind(item) for item in value]
        if not isinstance(value, dict):
            return value
        changed = {key: rebind(item) for key, item in value.items()}
        if set(value) == {"store", "commit", "key"}:
            assert value["store"] == original["store"]
            changed["commit"] = commit_map[value["commit"]]
        elif set(value) == {"commit", "seq"}:
            changed["commit"] = commit_map[value["commit"]]
        if "canonical_input_ref" in value:
            changed["canonical_input_ref"] = raw_input(value["canonical_input_ref"])
        return changed

    ordered = sorted(
        original["commits"].items(),
        key=lambda entry: next(
            item["next_seq"]
            for item in json.loads(entry[1])["footprints"]
            if item["access"] == "write"
        ),
    )
    for old, text in ordered:
        document = json.loads(text)
        assert digest(text.encode("utf-8")) == old
        assert canonical(document).decode("utf-8") == text
        assert document["model"] == previous_model
        changed = rebind(document)
        changed["model"] = current_model
        raw = canonical(changed)
        identity = digest(raw)
        commit_map[old] = identity
        commits[identity] = raw.decode("utf-8")

    # The oracle is the old committed expected receipt, never current projector output.
    expected = rebind(original["receipt"]["body"])
    expected["cut"]["model"] = current_model
    expected["cut"]["proof"] = digest(
        canonical({"store": original["store"], "model": current_model, "commits": sorted(commits)})
    )
    result = deepcopy(original)
    result["commits"] = commits
    result["content"] = content
    result["receipt"] = {"body": expected, "canonical_sha256": digest(canonical(expected))}
    result["identity_rebase_s2"] = {
        "parent_fixture": parent.name,
        "parent_sha256": digest(original_bytes),
        "parent_model": previous_model,
        "current_model": current_model,
        "commit_map": commit_map,
        "content_map": blob_map,
        "oracle": "Previous independently committed expected receipt; only typed Ref/Head identities, model, canonical input Ref and graph proof rebound. No projector imported or observed to manufacture expectations; only the authoritative model identity accessor is used.",
        "history": "Original generation_sources/projection_rebuild metadata remains historical; this is a new synthetic current-model history, never an old-home migration or relabelling.",
    }
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert parent.read_bytes() == original_bytes
    print(json.dumps({"target": str(target), "commits": len(commits), "content_rekeyed": len(blob_map), "sha256": digest(target.read_bytes())}))


if __name__ == "__main__":
    main()
