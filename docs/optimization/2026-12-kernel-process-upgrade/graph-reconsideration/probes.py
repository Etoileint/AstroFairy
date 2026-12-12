# ruff: noqa: INP001 - Standalone P2 experiment, not a product runtime package.
from __future__ import annotations

import hashlib
import json
import sqlite3
import sys
from datetime import UTC, datetime
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Any


def _graphlib_observations() -> list[dict[str, Any]]:
    predecessors = {"A": set(), "B": {"A"}, "C": {"B"}, "D": {"A"}}
    sorter = TopologicalSorter(predecessors)
    sorter.prepare()
    layers = []
    while sorter.is_active():
        ready = tuple(sorted(sorter.get_ready()))
        layers.append(list(ready))
        sorter.done(*ready)
    observations: list[dict[str, Any]] = [{"id": "O01", "topological_layers": layers}]
    graphs = {
        "O02": {"A": {"B"}, "B": {"A"}},
        "O03": {"source_task": {"maintenance_task"}, "maintenance_task": {"source_task"}},
    }
    for identity, graph in graphs.items():
        try:
            TopologicalSorter(graph).prepare()
        except CycleError:
            rejected = True
        else:
            rejected = False
        observations.append({"id": identity, "topological_sort_rejected_cycle": rejected})
    return observations


def _sqlite_observations() -> list[dict[str, Any]]:
    connection = sqlite3.connect(":memory:", isolation_level=None)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        enforced = connection.execute("PRAGMA foreign_keys").fetchone()
        if enforced != (1,):
            raise RuntimeError("The experiment requires foreign-key enforcement")
        connection.executescript("""
            CREATE TABLE nodes(id TEXT PRIMARY KEY, kind TEXT NOT NULL);
            CREATE TABLE edges(
                source TEXT NOT NULL REFERENCES nodes(id),
                relation TEXT NOT NULL,
                target TEXT NOT NULL REFERENCES nodes(id)
            );
        """)
        connection.executemany(
            "INSERT INTO nodes VALUES (?, ?)",
            [("plan", "plan"), ("content", "content"), *[(key, "intent") for key in "ABCD"]],
        )
        connection.executemany(
            "INSERT INTO edges VALUES (?, ?, ?)",
            [
                ("B", "depends_on", "A"),
                ("C", "depends_on", "B"),
                ("D", "depends_on", "A"),
                *[("plan", "contains", key) for key in "ABCD"],
            ],
        )
        rows = connection.execute(
            "WITH RECURSIVE affected(id) AS (SELECT ? UNION SELECT e.source "
            "FROM edges e JOIN affected a ON e.target = a.id WHERE e.relation = ?) "
            "SELECT id FROM affected ORDER BY id",
            ("B", "depends_on"),
        ).fetchall()
        affected = [row[0] for row in rows]
        connection.execute("INSERT INTO edges VALUES (?, ?, ?)", ("content", "answers", "plan"))
        unchecked = connection.execute(
            "SELECT COUNT(*) FROM edges WHERE relation = ?", ("answers",)
        ).fetchone()
        connection.execute("BEGIN IMMEDIATE")
        try:
            connection.execute("INSERT INTO nodes VALUES (?, ?)", ("new", "intent"))
            connection.execute("INSERT INTO edges VALUES (?, ?, ?)", ("new", "depends_on", "missing"))
        except sqlite3.IntegrityError:
            rejected = True
            connection.execute("ROLLBACK")
        else:
            rejected = False
            connection.execute("COMMIT")
        remaining = connection.execute("SELECT COUNT(*) FROM nodes WHERE id = ?", ("new",)).fetchone()
        return [
            {
                "id": "O04",
                "dependency_affected_set": affected,
                "unaffected_steps": sorted(set("ABCD") - set(affected)),
            },
            {"id": "O05", "existing_but_untyped_answers_edge_rows": unchecked[0]},
            {"id": "O06", "dangling_edge_rejected": rejected, "rolled_back_node_rows": remaining[0]},
        ]
    finally:
        connection.close()


def main() -> None:
    source = Path(__file__).resolve()
    observations = _graphlib_observations() + _sqlite_observations()
    expected = [
        {"id": "O01", "topological_layers": [["A"], ["B", "D"], ["C"]]},
        {"id": "O02", "topological_sort_rejected_cycle": True},
        {"id": "O03", "topological_sort_rejected_cycle": True},
        {"id": "O04", "dependency_affected_set": ["B", "C"], "unaffected_steps": ["A", "D"]},
        {"id": "O05", "existing_but_untyped_answers_edge_rows": 1},
        {"id": "O06", "dangling_edge_rejected": True, "rolled_back_node_rows": 0},
    ]
    if observations != expected:
        raise RuntimeError("A standard-library experiment differed from its expected observation")
    if any(name == "astrofairy" or name.startswith("astrofairy.") for name in sys.modules):
        raise RuntimeError("Product modules must not be imported in this experiment")
    result = {
        "format": 1,
        "recorded_at": datetime.now(UTC).isoformat(),
        "kind": "p2-standard-library-mechanism-experiment",
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "python": sys.version,
        "sqlite": sqlite3.sqlite_version,
        "product_runtime_imported": False,
        "observations": observations,
        "expected": expected,
        "limits": "Tiny graphlib/SQLite inputs only. Not a competing kernel prototype, production schema, "
        "performance or usability test. Dependency closure marks potential impact, "
        "not automatic invalidation. "
        "The SQLite schema intentionally has no domain-type validator.",
    }
    (source.parent / "evidence/probes.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    sys.stdout.write(
        json.dumps({"observations": len(observations), "status": "expected observations matched"}) + "\n"
    )


if __name__ == "__main__":
    main()
