# ruff: noqa: INP001 - Standalone mechanism sample, not a runtime package.
from __future__ import annotations

import hashlib
import json
import statistics
import sys
import tracemalloc
from datetime import UTC, datetime
from graphlib import TopologicalSorter
from pathlib import Path
from time import perf_counter
from typing import Any


def _fixture(count: int, edges: int, text_bytes: int) -> dict[str, Any]:
    nodes = [{"key": str(index), "intention": "Step"} for index in range(count)]
    for index in range(text_bytes // (1024 * 1024)):
        nodes[index]["intention"] = "x" * (1024 * 1024)
    pairs = [(after, before) for after in range(count) for before in range(after)][:edges]
    relations = [
        {"anchor": "plan", "kind": "depends_on", "source": str(after), "target": str(before)}
        for after, before in pairs
    ]
    return {"nodes": nodes, "relations": relations, "scope": "one synthetic plan"}


def _sample(body: dict[str, Any]) -> dict[str, Any]:
    tracemalloc.start()
    try:
        start = perf_counter()
        raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        encoded = perf_counter()
        digest = hashlib.sha256(raw).hexdigest()
        hashed = perf_counter()
        parsed = json.loads(raw)
        decoded = perf_counter()
        graph: dict[str, set[str]] = {node["key"]: set() for node in parsed["nodes"]}
        for edge in parsed["relations"]:
            graph[edge["source"]].add(edge["target"])
        ordered = tuple(TopologicalSorter(graph).static_order())
        ended = perf_counter()
        _current, peak = tracemalloc.get_traced_memory()
        return {
            "bytes": len(raw),
            "sha256": digest,
            "ordered_nodes": len(ordered),
            "encode_seconds": encoded - start,
            "hash_seconds": hashed - encoded,
            "parse_seconds": decoded - hashed,
            "graph_seconds": ended - decoded,
            "total_seconds": ended - start,
            "tracemalloc_peak_bytes": peak,
        }
    finally:
        tracemalloc.stop()


def main() -> None:
    source = Path(__file__).resolve()
    profile_path = source.parent / "limits.json"
    profile = json.loads(profile_path.read_text(encoding="utf-8"))["values"]
    result = []
    for nodes, edges, text in [(16, 24, 0), (256, 4096, 0), (256, 4096, 8 * 1024 * 1024)]:
        body = _fixture(nodes, edges, text)
        samples = [_sample(body) for _ in range(3)]
        if any(sample["bytes"] > profile["commit_bytes"] for sample in samples):
            raise RuntimeError("A selected sample exceeds the proposed byte limit")
        result.append(
            {
                "nodes": nodes,
                "dependency_edges": edges,
                "text_payload_bytes": text,
                "samples": samples,
                "median_seconds": statistics.median(sample["total_seconds"] for sample in samples),
                "maximum_peak_bytes": max(sample["tracemalloc_peak_bytes"] for sample in samples),
            }
        )
    receipt = {
        "format": 1,
        "recorded_at": datetime.now(UTC).isoformat(),
        "kind": "stdlib-resource-mechanism-samples",
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "limits_sha256": hashlib.sha256(profile_path.read_bytes()).hexdigest(),
        "python": sys.version,
        "samples": result,
        "limits": "Synthetic JSON encode/hash/parse and graphlib sorting; warm inputs and tracemalloc. "
        "Fixture creation is outside tracing. Not G2 validation, storage/restore or permissions. "
        "HTTP/GUI/layout, worst-case isolation, runtime budget enforcement or a product SLO.",
    }
    (source.parent / "evidence/calibration.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    sys.stdout.write(json.dumps({"samples": len(result), "repeats": 3}) + "\n")


if __name__ == "__main__":
    main()
