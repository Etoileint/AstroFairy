# ruff: noqa: INP001 - Standalone design recheck, not a product package.
# ruff: noqa: SLF001 - Reuses only helpers of the local frozen design model.
from __future__ import annotations

import copy
import hashlib
import importlib.util
import itertools
import json
import sqlite3
import sys
from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

type Ref = tuple[str, str, str]
type Head = tuple[str, int] | None


class _ModelError(ValueError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _require(value: bool, code: str) -> None:  # noqa: FBT001 - Checks a predicate, not a behavior switch.
    if not value:
        raise _ModelError(code)


def _raw(body: dict[str, Any]) -> bytes:
    return json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode()


def _digest(body: dict[str, Any]) -> str:
    return hashlib.sha256(_raw(body)).hexdigest()


def _head(value: dict[str, Any] | None) -> Head:
    if value is None:
        return None
    _require(set(value) == {"commit", "sequence"}, "head_shape")
    _require(type(value["sequence"]) is int and value["sequence"] > 0, "head_sequence")
    return value["commit"], value["sequence"]


def _required_head(value: Head) -> tuple[str, int]:
    if value is None:
        raise _ModelError("missing_required_head")
    return value


def _encoded_head(value: Head) -> dict[str, Any] | None:
    return None if value is None else {"commit": value[0], "sequence": value[1]}


@dataclass
class _State:
    batches: dict[str, dict[str, Any]] = field(default_factory=dict)
    streams: dict[str, Head] = field(default_factory=dict)
    slots: dict[tuple[str, str], Ref | None] = field(default_factory=dict)
    index: set[Ref] = field(default_factory=set)


def _writes(body: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {row["owner"]: row for row in body["participants"] if row["mode"] == "write"}


def _node(state: _State, ref: Ref) -> tuple[dict[str, Any], Head]:
    _require(ref[1] in state.batches, "missing_history")
    body = state.batches[ref[1]]
    _require(ref[0] == body["store"] and _digest(body) == ref[1], "record_seal")
    nodes = [node for node in body["nodes"] if node["key"] == ref[2]]
    _require(len(nodes) == 1, "missing_record")
    node = nodes[0]
    writers = _writes(body)
    _require(node["owner"] in writers, "record_without_write")
    return node, (ref[1], writers[node["owner"]]["sequence"])


def _existing(value: dict[str, Any]) -> Ref:
    _require(set(value) == {"store", "commit", "key"}, "reference_shape")
    return value["store"], value["commit"], value["key"]


def _history(state: _State, owner: str, head: Head, tick: Callable[[], None] | None = None) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    if tick is not None:
        tick()
    while head is not None:
        if tick is not None:
            tick()
        seal, sequence = head
        _require(seal not in seen and seal in state.batches, "missing_or_cyclic_history")
        seen.add(seal)
        body = state.batches[seal]
        _require(_digest(body) == seal, "history_seal")
        rows = [row for row in body["participants"] if row["owner"] == owner and row["mode"] == "write"]
        _require(len(rows) == 1 and rows[0]["sequence"] == sequence, "history_owner_sequence")
        previous = _head(rows[0]["previous"])
        _require(sequence == (1 if previous is None else previous[1] + 1), "history_gap")
        result.append(seal)
        head = previous
    return result


def _existing_values(body: dict[str, Any]) -> list[dict[str, Any]]:
    values: list[dict[str, Any]] = []
    for edge in body["relations"]:
        values.extend(edge[role] for role in ("anchor", "source", "target") if "local" not in edge[role])
    for change in body["head_changes"]:
        values.extend(
            change[role]
            for role in ("expected", "target", "basis")
            if change[role] is not None and "local" not in change[role]
        )
    return values


def _apply(state: _State, body: dict[str, Any], limits: dict[str, int]) -> _State:
    """Footprint/head/reference subset, not a full domain/schema/permission parser."""
    _require(len(_raw(body)) <= limits["commit_bytes"], "budget_commit_bytes")
    _require(len(body["nodes"]) <= limits["commit_records"], "budget_commit_records")
    _require(len(body["relations"]) <= limits["commit_relations"], "budget_commit_relations")
    _require(len(body["participants"]) <= limits["commit_participants"], "budget_commit_participants")
    reference_count = len(_existing_values(body)) + sum(
        row["previous"] is not None for row in body["participants"]
    )
    _require(reference_count <= limits["commit_existing_refs"], "budget_commit_existing_refs")
    owners = [row["owner"] for row in body["participants"]]
    _require(len(owners) == len(set(owners)), "duplicate_scope")
    for row in body["participants"]:
        _require(row["mode"] in {"read", "write"}, "footprint_mode")
        previous = _head(row["previous"])
        _require(state.streams.get(row["owner"]) == previous, "stale_scope")
        if row["mode"] == "read":
            _require("sequence" not in row, "read_has_sequence")
        else:
            _require(
                type(row["sequence"]) is int
                and row["sequence"] == (1 if previous is None else previous[1] + 1),
                "write_sequence",
            )
    writers = _writes(body)
    _require(bool(writers), "no_write")
    keys = [node["key"] for node in body["nodes"]] + [edge["key"] for edge in body["relations"]]
    _require(len(keys) == len(set(keys)), "duplicate_key")
    nodes = {node["key"]: node for node in body["nodes"]}
    _require(all(node["owner"] in writers for node in nodes.values()), "write_to_read_scope")
    seal = _digest(body)
    _require(seal not in state.batches, "already_committed")

    def resolve(value: dict[str, Any]) -> Ref:
        if set(value) == {"local"}:
            _require(value["local"] in nodes, "missing_local")
            return body["store"], seal, value["local"]
        ref = _existing(value)
        _require(ref[0] == body["store"], "foreign_store")
        target, birth = _node(state, ref)
        _require(
            birth is not None
            and birth[0] in _history(state, target["owner"], state.streams.get(target["owner"])),
            "uncommitted_reference",
        )
        return ref

    for edge in body["relations"]:
        _require(set(edge["anchor"]) == {"local"}, "old_anchor")
        anchor = resolve(edge["anchor"])
        _require(nodes[anchor[2]]["owner"] in writers, "anchor_without_write")
        resolve(edge["source"])
        resolve(edge["target"])
    changes = body["head_changes"]
    slots = [(change["owner"], change["slot"]) for change in changes]
    _require(len(slots) == len(set(slots)), "duplicate_slot")
    updates = {}
    for change in changes:
        _require(change["owner"] in writers, "head_in_read_scope")
        slot = change["owner"], change["slot"]
        expected = None if change["expected"] is None else resolve(change["expected"])
        _require(state.slots.get(slot) == expected, "stale_slot")
        _require(set(change["basis"]) == {"local"}, "old_head_basis")
        basis = resolve(change["basis"])
        _require(nodes[basis[2]]["owner"] == change["owner"], "foreign_head_basis")
        updates[slot] = None if change["target"] is None else resolve(change["target"])
    result = copy.deepcopy(state)
    result.batches[seal] = copy.deepcopy(body)
    result.slots.update(updates)
    for owner, row in writers.items():
        result.streams[owner] = (seal, row["sequence"])
    result.index.update((body["store"], seal, key) for key in nodes)
    return result


def _close(state: _State, requested: dict[str, Head], limits: dict[str, int]) -> dict[str, Any]:
    selected = dict(requested)
    queue = deque((owner, head, 0) for owner, head in sorted(requested.items()))
    decoded: set[str] = set()
    source_nodes: dict[Ref, dict[str, Any]] = {}
    counts = {"work": 0, "bytes": 0, "refs": 0}

    def work(amount: int = 1) -> None:
        counts["work"] += amount
        _require(counts["work"] <= limits["read_records_and_relations"], "budget_read_work")

    def history(owner: str, head: Head) -> list[str]:
        return _history(state, owner, head, work)

    def contains(owner: str, head: Head, required: Head) -> bool:
        if required is None:
            return True
        history(owner, required)
        return required[0] in history(owner, head)

    def need(owner: str, required: Head, depth: int) -> None:
        work()
        if required is not None:
            counts["refs"] += 1
            _require(counts["refs"] <= limits["read_ref_total"], "budget_read_refs")
        if owner in selected and contains(owner, selected[owner], required):
            return
        _require(owner not in requested, "contradictory_explicit_cut")
        if owner in selected:
            _require(contains(owner, required, selected[owner]), "incompatible_required_prefixes")
        _require(depth <= limits["read_ref_depth"], "budget_read_depth")
        selected[owner] = required
        _require(len(selected) <= limits["read_scopes"], "budget_read_scopes")
        queue.append((owner, required, depth))

    _require(len(selected) <= limits["read_scopes"], "budget_read_scopes")
    while queue:
        owner, head, depth = queue.popleft()
        for seal in history(owner, head):
            if seal in decoded:
                continue
            body = state.batches[seal]
            counts["bytes"] += len(_raw(body))
            _require(counts["bytes"] <= limits["read_commit_bytes"], "budget_read_bytes")
            work(
                len(body["nodes"])
                + len(body["relations"])
                + len(body["participants"])
                + len(body["head_changes"])
                + 1
            )
            decoded.add(seal)
            for row in body["participants"]:
                required = (seal, row["sequence"]) if row["mode"] == "write" else _head(row["previous"])
                need(row["owner"], required, depth + 1)
            for value in _existing_values(body):
                ref = _existing(value)
                target, birth = _node(state, ref)
                need(target["owner"], birth, depth + 1)
            source_nodes.update(((body["store"], seal, node["key"]), node) for node in body["nodes"])
    return {"heads": selected, "nodes": source_nodes, "counts": counts}


def _project(closed: dict[str, Any], owners: set[str], refs: set[Ref]) -> list[Ref]:
    return sorted(ref for ref, node in closed["nodes"].items() if node["owner"] in owners or ref in refs)


def _make(
    state: _State, name: str, owners: list[str], reads: dict[str, Head] | None = None
) -> dict[str, Any]:
    rows = []
    for owner in owners:
        previous = state.streams.get(owner)
        rows.append(
            {
                "owner": owner,
                "mode": "write",
                "previous": _encoded_head(previous),
                "sequence": 1 if previous is None else previous[1] + 1,
            }
        )
    rows.extend(
        {"owner": owner, "mode": "read", "previous": _encoded_head(head)}
        for owner, head in (reads or {}).items()
    )
    return {
        "format": "recheck-footprint-subset",
        "store": "fixture-store",
        "nonce": name,
        "participants": rows,
        "nodes": [
            {"key": "n-" + owner, "kind": "note", "owner": owner, "fields": {"text": name}}
            for owner in owners
        ],
        "relations": [],
        "head_changes": [],
    }


def _trace(limits: dict[str, int]) -> tuple[_State, dict[str, list[Head]]]:
    state = _State()
    heads: dict[str, list[Head]] = {owner: [None] for owner in "ABC"}
    for owner in "ABC":
        state = _apply(state, _make(state, owner.lower() + "0", [owner]), limits)
        heads[owner].append(state.streams[owner])
    state = _apply(state, _make(state, "joint", ["A", "B"], {"C": heads["C"][1]}), limits)
    heads["A"].append(state.streams["A"])
    heads["B"].append(state.streams["B"])
    state = _apply(state, _make(state, "c1", ["C"], {"A": heads["A"][2]}), limits)
    heads["C"].append(state.streams["C"])
    state = _apply(state, _make(state, "a2", ["A"], {"C": heads["C"][2]}), limits)
    heads["A"].append(state.streams["A"])
    return state, heads


def _oracle() -> set[tuple[int, int, int]]:
    predecessors = {
        "a0": set(),
        "b0": set(),
        "c0": set(),
        "joint": {"a0", "b0", "c0"},
        "c1": {"joint"},
        "a2": {"c1"},
    }
    writes = {"a0": (0,), "b0": (1,), "c0": (2,), "joint": (0, 1), "c1": (2,), "a2": (0,)}
    states = {(0, 0, 0)}
    for ordering in itertools.permutations(predecessors):
        done: set[str] = set()
        state = [0, 0, 0]
        prefix = [(0, 0, 0)]
        for operation in ordering:
            if not predecessors[operation] <= done:
                break
            done.add(operation)
            for index in writes[operation]:
                state[index] += 1
            prefix.append((state[0], state[1], state[2]))
        else:
            states.update(prefix)
    return states


def _error(action: Any) -> str:
    try:
        action()
    except _ModelError as exc:
        return exc.code
    return "accepted"


def _old_model(folder: Path) -> tuple[Any, dict[str, Any]]:
    source = folder.parent / "model.py"
    spec = importlib.util.spec_from_file_location("_g2_first_p4_model", source)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load first P4 standalone model")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    frozen = folder.parent / "evidence/input/worked-example.json.source"
    with TemporaryDirectory(prefix="astrofairy-g2-recheck-") as temporary:
        base = Path(temporary)
        supplied = base / "graph/p4"
        supplied.mkdir(parents=True)
        (base / "graph/p3").mkdir()
        (base / "graph/p3/worked-example.json").write_bytes(frozen.read_bytes())
        result: dict[str, Any] = module._run(supplied)
    result["retained_guard_model"] = module._retained_model(folder.parent)
    result["source_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    result["frozen_fixture_sha256"] = hashlib.sha256(frozen.read_bytes()).hexdigest()
    return module, result


def _slot_values(state: _State) -> dict[tuple[str, str], dict[str, Any] | None]:
    return {slot: None if ref is None else _node(state, ref)[0] for slot, ref in state.slots.items()}


def _extra_cases(case: Callable[..., None], limits: dict[str, int]) -> None:
    state = _State()
    state = _apply(state, _make(state, "b0", ["B"]), limits)
    birth = _required_head(state.streams["B"])
    state = _apply(state, _make(state, "b1", ["B"]), limits)
    latest = state.streams["B"]
    body = _make(state, "historical-reference", ["A"])
    body["relations"] = [
        {
            "key": "r",
            "kind": "fixture-reference",
            "anchor": {"local": "n-A"},
            "source": {"local": "n-A"},
            "target": {"store": "fixture-store", "commit": birth[0], "key": "n-B"},
        }
    ]
    state = _apply(state, body, limits)
    request = {"A": state.streams["A"]}
    closed = _close(state, request, limits)
    case(
        "immutable-ref-does-not-cas-or-advance-target-current-head",
        state.streams["B"] == latest and closed["heads"]["B"] == birth,
        expected=True,
    )
    case(
        "historical-ref-birth-cannot-be-excluded-from-explicit-cut",
        _error(lambda: _close(state, {**request, "B": None}, limits)),
        expected="contradictory_explicit_cut",
    )
    case(
        "historical-ref-can-coexist-with-later-explicit-target-prefix",
        _close(state, {**request, "B": latest}, limits)["heads"]["B"] == latest,
        expected=True,
    )
    bad = _make(state, "read-only-slot", ["A"], {"B": latest})
    bad["head_changes"] = [
        {"owner": "B", "slot": "note", "expected": None, "target": None, "basis": {"local": "n-A"}}
    ]
    case(
        "read-scope-cannot-change-head-slot",
        _error(lambda: _apply(state, bad, limits)),
        expected="head_in_read_scope",
    )
    case(
        "forged-head-sequence-rejected",
        _error(lambda: _close(state, {"B": (birth[0], birth[1] + 1)}, limits)),
        expected="history_owner_sequence",
    )
    bad_state = copy.deepcopy(state)
    bad_state.batches[birth[0]]["nonce"] = "tampered"
    case(
        "historical-reference-source-tampering-rejected",
        _error(lambda: _close(bad_state, request, limits)),
        expected="record_seal",
    )
    chain = _State()
    for index in reversed(range(66)):
        owner = f"scope-{index:02d}"
        reads = {} if index == 65 else {f"scope-{index + 1:02d}": chain.streams[f"scope-{index + 1:02d}"]}
        chain = _apply(chain, _make(chain, owner, [owner], reads), limits)
    case(
        "actual-depth-64-chain-accepted",
        len(_close(chain, {"scope-01": chain.streams["scope-01"]}, limits)["heads"]),
        expected=65,
    )
    case(
        "actual-depth-65-chain-explicitly-refused",
        _error(lambda: _close(chain, {"scope-00": chain.streams["scope-00"]}, limits)),
        expected="budget_read_depth",
    )


def _sql_readonly() -> list[dict[str, Any]]:
    results = []
    for fail_after in range(6):
        with sqlite3.connect(":memory:") as db:
            db.executescript(
                "CREATE TABLE commits(id TEXT PRIMARY KEY);"
                "CREATE TABLE footprints(commit_id TEXT, owner TEXT, mode TEXT, previous TEXT, next_seq INT);"
                "CREATE TABLE heads(owner TEXT PRIMARY KEY, head TEXT);"
                "CREATE TABLE semantic(owner TEXT, value TEXT);"
                "INSERT INTO heads VALUES ('A','a0'),('B','b0');"
            )
            steps = [
                ("INSERT INTO commits VALUES (?)", ("c1",)),
                ("INSERT INTO footprints VALUES (?,?,?,?,?)", ("c1", "A", "write", "a0", 2)),
                ("INSERT INTO footprints VALUES (?,?,?,?,?)", ("c1", "B", "read", "b0", None)),
                ("UPDATE heads SET head=? WHERE owner=?", ("c1", "A")),
                ("INSERT INTO semantic VALUES (?,?)", ("A", "result")),
            ]
            db.execute("BEGIN IMMEDIATE")
            try:
                for number, (sql, values) in enumerate(steps, 1):
                    db.execute(sql, values)
                    if number == fail_after:
                        raise _ModelError("injected_after_mutation")
                db.commit()
            except _ModelError:
                db.rollback()
            heads = dict(db.execute("SELECT owner,head FROM heads"))
            counts = tuple(
                db.execute(query).fetchone()[0]
                for query in (
                    "SELECT count(*) FROM commits",
                    "SELECT count(*) FROM footprints",
                    "SELECT count(*) FROM semantic",
                )
            )
            expected = (
                ({"A": "c1", "B": "b0"}, (1, 2, 1))
                if fail_after == 0
                else ({"A": "a0", "B": "b0"}, (0, 0, 0))
            )
            observed = heads, counts
            results.append(
                {
                    "fail_after_mutation": fail_after or None,
                    "observed": observed,
                    "expected": expected,
                    "pass": observed == expected,
                }
            )
    return results


def _run(folder: Path) -> dict[str, Any]:
    parent = folder.parents[1]
    limits = json.loads((parent / "p3/limits.json").read_text(encoding="utf-8"))["values"]
    old, retained = _old_model(folder)
    illustration = json.loads((parent / "p3/worked-example.json").read_text(encoding="utf-8"))
    example_state = _State(streams={"library:L": None})
    known: dict[Ref, dict[str, Any]] = {}
    for batch in illustration["batches"]:
        _require(_digest(batch["body"]) == batch["digest"], "illustration_seal")
        additions = old._validate(batch["body"], known)
        known.update(additions)
        example_state = _apply(example_state, batch["body"], limits)
    cases: list[dict[str, Any]] = []

    def case(name: str, observed: Any, *, expected: Any) -> None:
        cases.append({"id": name, "observed": observed, "expected": expected, "pass": observed == expected})

    case("read-empty-library-does-not-write-it", example_state.streams["library:L"], expected=None)
    task_head = _required_head(example_state.streams["task:T"])
    case("task-stream-advances-twice", task_head[1], expected=2)
    closed = _close(example_state, {"task:T": example_state.streams["task:T"]}, limits)
    case(
        "empty-read-witness-is-internal-prefix",
        "library:L" in closed["heads"] and closed["heads"]["library:L"] is None,
        expected=True,
    )
    case("example-still-has-nine-records", len(closed["nodes"]), expected=9)
    state, heads = _trace(limits)
    oracle = _oracle()
    full = []
    for vector in itertools.product(range(4), range(3), range(3)):
        request = {owner: heads[owner][index] for owner, index in zip("ABC", vector, strict=True)}
        observed = _error(lambda request=request: _close(state, request, limits)) == "accepted"
        expected = vector in oracle
        _require(observed == expected, "full_cut_oracle")
        full.append({"cut": vector, "accepted": observed, "expected": expected})
    partial = []
    for choices in itertools.product(range(-1, 4), range(-1, 3), range(-1, 3)):
        request = {
            owner: heads[owner][index] for owner, index in zip("ABC", choices, strict=True) if index >= 0
        }
        possible = [
            vector
            for vector in oracle
            if all(index < 0 or index == vector[offset] for offset, index in enumerate(choices))
        ]
        try:
            result = _close(state, request, limits)
        except _ModelError:
            observed = False
        else:
            observed = True
            minimum = (
                tuple(min(vector[index] for vector in possible) for index in range(3)) if possible else ()
            )
            actual = tuple(
                0 if result["heads"].get(owner) is None else result["heads"][owner][1] for owner in "ABC"
            )
            _require(actual == minimum, "nonminimal_internal_prefix")
        _require(observed == bool(possible), "partial_cut_oracle")
        partial.append({"selection": choices, "accepted": observed, "expected": bool(possible)})
    one = _close(state, {"A": heads["A"][2]}, limits)
    case("internal-closure-stops-before-later-c-update", one["heads"]["C"][1], expected=1)
    disclosed = _project(one, {"A"}, set())
    case(
        "internal-witness-does-not-grant-b-or-c",
        sorted({one["nodes"][ref]["owner"] for ref in disclosed}),
        expected=["A"],
    )
    b0_head = _required_head(heads["B"][1])
    b0_ref = ("fixture-store", b0_head[0], "n-B")
    disclosed = _project(one, {"A"}, {b0_ref})
    case(
        "exact-record-grant-does-not-grant-later-b",
        len([ref for ref in disclosed if one["nodes"][ref]["owner"] == "B"]),
        expected=1,
    )
    bad = _make(state, "stale", ["A"], {"B": heads["B"][1]})
    before = copy.deepcopy(state)
    case(
        "stale-current-state-read-is-rejected",
        _error(lambda: _apply(state, bad, limits)),
        expected="stale_scope",
    )
    case("failed-validation-leaves-all-source-and-derived-state-unchanged", state == before, expected=True)
    bad = _make(state, "readonly-record", ["A"], {"B": state.streams["B"]})
    bad["nodes"][0]["owner"] = "B"
    case(
        "read-scope-cannot-own-new-record",
        _error(lambda: _apply(state, bad, limits)),
        expected="write_to_read_scope",
    )
    bad = _make(state, "readonly-sequence", ["A"], {"B": state.streams["B"]})
    bad["participants"][-1]["sequence"] = 3
    case(
        "read-scope-cannot-carry-new-sequence",
        _error(lambda: _apply(state, bad, limits)),
        expected="read_has_sequence",
    )
    duplicate = _make(state, "duplicate-slot", ["A"])
    duplicate["head_changes"] = [
        {
            "owner": "A",
            "slot": "note",
            "expected": None,
            "target": {"local": "n-A"},
            "basis": {"local": "n-A"},
        },
        {"owner": "A", "slot": "note", "expected": None, "target": None, "basis": {"local": "n-A"}},
    ]
    case(
        "duplicate-owner-slot-rejected-before-mutation",
        _error(lambda: _apply(state, duplicate, limits)),
        expected="duplicate_slot",
    )
    disjoint = copy.deepcopy(duplicate)
    disjoint["head_changes"][1]["slot"] = "other"
    forward = _apply(state, disjoint, limits)
    disjoint["head_changes"].reverse()
    reverse = _apply(state, disjoint, limits)
    case(
        "disjoint-slot-order-preserves-logical-values",
        _slot_values(forward) == _slot_values(reverse),
        expected=True,
    )
    missing = copy.deepcopy(state)
    missing.batches.pop(b0_head[0])
    case(
        "missing-participant-history-not-a-complete-view",
        _error(lambda: _close(missing, {"A": heads["A"][2]}, limits)),
        expected="missing_or_cyclic_history",
    )
    unindexed = copy.deepcopy(state)
    unindexed.index.clear()
    rebuilt = _close(unindexed, {"A": heads["A"][2]}, limits)
    case(
        "lost-derived-index-does-not-erase-source-records",
        set(rebuilt["nodes"]) == set(one["nodes"]),
        expected=True,
    )
    reduced = {**limits, "read_scopes": 2}
    case(
        "closure-budget-is-explicit-failure",
        _error(lambda: _close(state, {"A": heads["A"][2]}, reduced)),
        expected="budget_read_scopes",
    )
    reduced = {**limits, "read_records_and_relations": 1}
    case(
        "history-work-counted-before-output",
        _error(lambda: _close(state, {"A": heads["A"][2]}, reduced)),
        expected="budget_read_work",
    )
    reduced = {**limits, "commit_bytes": 1}
    candidate = _make(state, "oversized", ["A"])
    case(
        "commit-byte-budget-precedes-mutation",
        _error(lambda: _apply(state, candidate, reduced)),
        expected="budget_commit_bytes",
    )
    _extra_cases(case, limits)
    sql_cases = _sql_readonly()
    _require(all(item["pass"] for item in cases + sql_cases), "recheck_case")
    return {
        "cases": cases,
        "sqlite_readonly_cases": sql_cases,
        "full_cut_vectors": full,
        "partial_cut_selections": partial,
        "oracle_reachable_states": sorted(oracle),
        "first_p4_reexecuted_on_frozen_input": retained,
    }


def main() -> None:
    source = Path(__file__).resolve()
    manifest_file = source.parent / "evidence/input/manifest.json"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    project = source.parents[6]
    for row in manifest["files"]:
        snapshot = manifest_file.parent / row["snapshot"]
        for supplied in (project / row["path"], snapshot):
            _require(hashlib.sha256(supplied.read_bytes()).hexdigest() == row["sha256"], "input_identity")
    result = _run(source.parent)
    if any(name == "astrofairy" or name.startswith("astrofairy.") for name in sys.modules):
        raise RuntimeError("The design recheck must not import the product runtime")
    root = source.parents[2]
    receipt = {
        "format": 1,
        "recorded_at": datetime.now(UTC).isoformat(),
        "kind": "executor-g2-merged-recheck-model",
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "illustration_sha256": hashlib.sha256((root / "p3/worked-example.json").read_bytes()).hexdigest(),
        "limits_sha256": hashlib.sha256((root / "p3/limits.json").read_bytes()).hexdigest(),
        "input_manifest_sha256": hashlib.sha256(manifest_file.read_bytes()).hexdigest(),
        "product_runtime_imported": False,
        "independent_verification": False,
        **result,
        "limits": "Finite metadata/reference/head/closure model and necessary old guards only. "
        "Independent oracle enumerates legal recorded-dependency interleavings, not certified physical "
        "wall-clock snapshots. No full schema/domain/permission parser, product concurrency/crash recovery, "
        "HTTP/GUI, runtime resource isolation or performance acceptance. Reduced test budgets exercise "
        "model failures, not OS enforcement. Bodies are preloaded fixture objects, not a streaming parser.",
    }
    (source.parent / "evidence/model.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    sys.stdout.write(
        json.dumps(
            {
                "cases": len(result["cases"]),
                "full_cuts": len(result["full_cut_vectors"]),
                "partial_cuts": len(result["partial_cut_selections"]),
            }
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
