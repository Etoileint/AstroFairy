# ruff: noqa: INP001 - Bounded design experiment, not a product package.
from __future__ import annotations

import copy
import hashlib
import importlib.util
import itertools
import json
import sqlite3
import sys
from datetime import UTC, datetime
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Any

type Ref = tuple[str, str, str]

_KINDS = {"task.created", "agreement", "intent", "plan", "note"}
_ROLES = {
    "task.initial_agreement": ("task.created", "task.created", "agreement"),
    "plan.agreement": ("plan", "plan", "agreement"),
    "plan.has_intent": ("plan", "plan", "intent"),
    "plan.depends_on": ("plan", "intent", "intent"),
    "plan.revises": ("plan", "plan", "plan"),
    "intent.revises": ("intent", "intent", "intent"),
    "note.responds_to": ("note", "note", "plan"),
}


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode()


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _require(value: bool, reason: str) -> None:  # noqa: FBT001 - Checks one predicate, not a behavior switch.
    if not value:
        raise ValueError(reason)


def _ref(value: dict[str, Any], body: dict[str, Any], known: dict[Ref, dict[str, Any]]) -> Ref:
    if set(value) == {"local"}:
        _require(any(node["key"] == value["local"] for node in body["nodes"]), "missing local endpoint")
        return body["store"], _digest(body), value["local"]
    _require(set(value) == {"store", "commit", "key"}, "invalid reference shape")
    result = value["store"], value["commit"], value["key"]
    _require(result[0] == body["store"] and result in known, "foreign or unknown endpoint")
    return result


def _validate(
    body: dict[str, Any],
    known: dict[Ref, dict[str, Any]],
    *,
    weakened: frozenset[str] = frozenset(),
    command: str = "domain",
    registry: dict[str, frozenset[str]] | None = None,
) -> dict[Ref, dict[str, Any]]:
    """Only the illustration kind/role subset; not the full proposed registry."""
    allowed = {kind: frozenset({"domain"}) for kind in _KINDS}
    allowed["note"] = frozenset({"domain", "describe"})
    if registry is not None:
        allowed = registry
    nodes = body["nodes"]
    relations = body["relations"]
    keys = [node["key"] for node in nodes] + [edge["key"] for edge in relations]
    _require(all(isinstance(key, str) for key in keys) and len(keys) == len(set(keys)), "duplicate key")
    owners = [participant["owner"] for participant in body["participants"]]
    _require(len(owners) == len(set(owners)), "duplicate participant")
    _require(all(node["owner"] in owners for node in nodes), "undeclared owner")
    if "schema" not in weakened:
        _require(all(node["kind"] in allowed for node in nodes), "unknown kind")
    if "writer" not in weakened:
        _require(
            all(command in allowed.get(node["kind"], frozenset({"domain"})) for node in nodes), "wrong writer"
        )
        _require(command != "describe" or not body["head_changes"], "descriptive writer changes a head")
    current = {(body["store"], _digest(body), node["key"]): node for node in nodes}
    available = {**known, **current}
    for edge in relations:
        _require(edge["kind"] in _ROLES, "unknown role")
        refs = tuple(_ref(edge[role], body, known) for role in ("anchor", "source", "target"))
        if "anchor" not in weakened:
            _require(set(edge["anchor"]) == {"local"}, "old anchor")
        kinds = tuple(available[identity]["kind"] for identity in refs)
        _require(kinds == _ROLES[edge["kind"]], "wrong role endpoint kind")
        _require(len({available[identity]["owner"] for identity in refs}) == 1, "wrong owner")
        if edge["kind"] != "plan.depends_on":
            _require(refs[0] == refs[1], "anchor is not the declaring source")
    for plan_ref, plan in current.items():
        if plan["kind"] != "plan":
            continue
        anchored = [edge for edge in relations if _ref(edge["anchor"], body, known) == plan_ref]
        member_rows = [edge for edge in anchored if edge["kind"] == "plan.has_intent"]
        members = {_ref(edge["target"], body, known) for edge in member_rows}
        _require(0 < len(members) <= 256 and len(members) == len(member_rows), "invalid member count")
        labels = [available[member]["fields"]["key"] for member in members]
        order = plan["fields"]["display_order"]
        _require(len(labels) == len(set(labels)) == len(order) and set(labels) == set(order), "invalid order")
        agreement = [edge for edge in anchored if edge["kind"] == "plan.agreement"]
        _require(len(agreement) == 1, "agreement cardinality")
        graph: dict[Ref, set[Ref]] = {member: set() for member in members}
        pairs = []
        for edge in anchored:
            if edge["kind"] != "plan.depends_on":
                continue
            after, before = (_ref(edge[role], body, known) for role in ("source", "target"))
            if "membership" not in weakened:
                _require(after in members and before in members, "dependency outside plan")
            _require(after != before, "self dependency")
            graph.setdefault(after, set()).add(before)
            pairs.append((after, before))
        _require(len(pairs) == len(set(pairs)), "duplicate dependency")
        if "cycle" not in weakened:
            TopologicalSorter(graph).prepare()
    return current


def _head_changes(
    pre: dict[str, str], changes: list[tuple[str, str | None, str]], *, weakened: frozenset[str] = frozenset()
) -> dict[str, str]:
    slots = [slot for slot, _old, _new in changes]
    if "slot" not in weakened:
        _require(len(slots) == len(set(slots)), "duplicate slot")
    _require(all(pre.get(slot) == old for slot, old, _new in changes), "stale head")
    return {**pre, **{slot: new for slot, _old, new in changes}}


def _cut_consistent(cut: tuple[int, int], *, weakened: frozenset[str] = frozenset()) -> bool:
    if "cut" in weakened:
        return all(0 <= value <= 3 for value in cut)
    return (cut[0] >= 2) == (cut[1] >= 2)


def _query_edges(
    journal: set[str], index: set[str], verification: str, *, weakened: frozenset[str] = frozenset()
) -> set[str] | None:
    if "index" in weakened:
        return index
    if verification != "complete":
        return None
    return journal


def _disclose(
    available: set[str], granted: set[str], connected: set[str], *, weakened: frozenset[str] = frozenset()
) -> set[str]:
    return available & (connected if "grant" in weakened else granted)


def _selected_pairs(
    example: dict[str, Any], plan: dict[str, str], *, weakened: frozenset[str] = frozenset()
) -> set[tuple[Ref, Ref]]:
    known = {
        (batch["body"]["store"], batch["digest"], node["key"]): node
        for batch in example["batches"]
        for node in batch["body"]["nodes"]
    }
    selected = plan["store"], plan["commit"], plan["key"]
    pairs = set()
    for batch in example["batches"]:
        body = batch["body"]
        for edge in body["relations"]:
            if edge["kind"] != "plan.depends_on":
                continue
            if "plan-anchor" not in weakened and _ref(edge["anchor"], body, known) != selected:
                continue
            pairs.add((_ref(edge["source"], body, known), _ref(edge["target"], body, known)))
    return pairs


def _same_target(
    left: dict[str, Any], right: dict[str, Any], *, weakened: frozenset[str] = frozenset()
) -> bool:
    key = "record" if "value" in weakened else "value"
    return _canonical(left[key]) == _canonical(right[key])


def _call_plan(original: str, current: str, *, weakened: frozenset[str] = frozenset()) -> str:
    return current if "call" in weakened else original


def _reachable_cuts() -> set[tuple[int, int]]:
    """Independent prefix oracle from legal physical commit interleavings."""
    operations = ("a0", "b0", "joint", "a2", "b2")
    predecessors = {"a0": set(), "b0": set(), "joint": {"a0", "b0"}, "a2": {"joint"}, "b2": {"joint"}}
    reachable = {(0, 0)}
    for ordering in itertools.permutations(operations):
        done: set[str] = set()
        a = b = 0
        prefix = [(a, b)]
        for operation in ordering:
            if not predecessors[operation] <= done:
                break
            done.add(operation)
            a += operation in {"a0", "joint", "a2"}
            b += operation in {"b0", "joint", "b2"}
            prefix.append((a, b))
        else:
            reachable.update(prefix)
    return reachable


def _read_cut_consistent(cut: tuple[int, int], *, weakened: frozenset[str] = frozenset()) -> bool:
    return "read-cut" in weakened or cut[0] < 2 or cut[1] >= 2


def _reachable_read_cuts() -> set[tuple[int, int]]:
    operations = ("a0", "b0", "b1", "a-observed-b1")
    predecessors = {"a0": set(), "b0": set(), "b1": {"b0"}, "a-observed-b1": {"a0", "b1"}}
    reachable = {(0, 0)}
    for ordering in itertools.permutations(operations):
        done: set[str] = set()
        a = b = 0
        prefix = [(a, b)]
        for operation in ordering:
            if not predecessors[operation] <= done:
                break
            done.add(operation)
            a += operation in {"a0", "a-observed-b1"}
            b += operation in {"b0", "b1"}
            prefix.append((a, b))
        else:
            reachable.update(prefix)
    return reachable


def _acyclic_oracle(nodes: int, pairs: list[tuple[int, int]]) -> bool:
    reachable = [[False] * nodes for _ in range(nodes)]
    for after, before in pairs:
        reachable[after][before] = True
    for middle in range(nodes):
        for left in range(nodes):
            for right in range(nodes):
                reachable[left][right] |= reachable[left][middle] and reachable[middle][right]
    return not any(reachable[index][index] for index in range(nodes))


class _InjectedError(RuntimeError):
    pass


def _sqlite_atomicity() -> list[dict[str, Any]]:
    results = []
    statements = [
        ("INSERT INTO commits VALUES (?)", ("joint",)),
        ("INSERT INTO participants VALUES (?, ?, ?)", ("A", 1, "joint")),
        ("INSERT INTO participants VALUES (?, ?, ?)", ("B", 1, "joint")),
        ("UPDATE heads SET value = ? WHERE owner = ? AND value = ?", ("joint", "A", "root")),
        ("UPDATE heads SET value = ? WHERE owner = ? AND value = ?", ("joint", "B", "root")),
        ("INSERT INTO semantic VALUES (?, ?, ?)", ("A", "plan", "new")),
        ("INSERT INTO semantic VALUES (?, ?, ?)", ("B", "choice", "new")),
    ]
    for fail_after in range(-1, len(statements)):
        connection = sqlite3.connect(":memory:", isolation_level=None)
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.executescript("""
                CREATE TABLE commits(id TEXT PRIMARY KEY);
                CREATE TABLE participants(owner TEXT, seq INTEGER, batch TEXT REFERENCES commits(id),
                    PRIMARY KEY(owner, seq));
                CREATE TABLE heads(owner TEXT PRIMARY KEY, value TEXT);
                CREATE TABLE semantic(owner TEXT, slot TEXT, value TEXT, PRIMARY KEY(owner, slot));
                INSERT INTO heads VALUES ('A', 'root'), ('B', 'root');
            """)
            connection.execute("BEGIN IMMEDIATE")
            try:
                for index, (statement, parameters) in enumerate(statements):
                    cursor = connection.execute(statement, parameters)
                    if statement.startswith("UPDATE"):
                        _require(cursor.rowcount == 1, "fixture CAS failed")
                    if index == fail_after:
                        raise _InjectedError("Injected after one mutation")
            except _InjectedError:
                connection.execute("ROLLBACK")
            else:
                connection.execute("COMMIT")
            observed = {
                "commits": connection.execute("SELECT COUNT(*) FROM commits").fetchone()[0],
                "participants": connection.execute("SELECT COUNT(*) FROM participants").fetchone()[0],
                "heads": connection.execute("SELECT owner, value FROM heads ORDER BY owner").fetchall(),
                "semantic": connection.execute("SELECT COUNT(*) FROM semantic").fetchone()[0],
            }
            success = fail_after == -1
            expected = {
                "commits": int(success),
                "participants": 2 if success else 0,
                "heads": [("A", "joint" if success else "root"), ("B", "joint" if success else "root")],
                "semantic": 2 if success else 0,
            }
            _require(observed == expected, "partial atomic transaction")
            results.append({"fail_after": fail_after, "observed": observed, "pass": observed == expected})
        finally:
            connection.close()
    return results


def _rejected(
    body: dict[str, Any], known: dict[Ref, dict[str, Any]], weakened: frozenset[str] = frozenset()
) -> bool:
    try:
        _validate(body, known, weakened=weakened)
    except (ValueError, CycleError):
        return True
    return False


def _run(folder: Path) -> dict[str, Any]:
    example = json.loads((folder.parent / "p3/worked-example.json").read_text(encoding="utf-8"))
    first, second = [batch["body"] for batch in example["batches"]]
    known = _validate(first, {})
    second_nodes = _validate(second, known)
    cases: list[dict[str, Any]] = []

    def case(identity: str, observed: Any, *, expected: Any, scope: str) -> None:
        cases.append(
            {
                "id": identity,
                "observed": observed,
                "expected": expected,
                "pass": observed == expected,
                "scope": scope,
            }
        )

    case(
        "valid-p3-record-count",
        len(known) + len(second_nodes),
        expected=9,
        scope="positive illustration subset",
    )
    bad = copy.deepcopy(second)
    bad["nodes"].append(copy.deepcopy(bad["nodes"][0]))
    case("reject-duplicate-local-key", _rejected(bad, known), expected=True, scope="identity")
    bad = copy.deepcopy(second)
    bad["nodes"][0]["kind"] = "unregistered"
    case("reject-unknown-kind", _rejected(bad, known), expected=True, scope="closed subset registry")
    schema_mutation = copy.deepcopy(first)
    schema_mutation["nodes"].append({"key": "extra", "kind": "unregistered", "owner": "task:T", "fields": {}})
    bad = copy.deepcopy(second)
    bad["participants"].append(copy.deepcopy(bad["participants"][0]))
    case("reject-duplicate-participant", _rejected(bad, known), expected=True, scope="scope")
    bad = copy.deepcopy(second)
    bad["nodes"][0]["owner"] = "task:foreign"
    case("reject-undeclared-owner", _rejected(bad, known), expected=True, scope="scope")
    bad = copy.deepcopy(second)
    bad["relations"][0]["target"]["store"] = "other"
    case("reject-foreign-store", _rejected(bad, known), expected=True, scope="reference")
    bad = copy.deepcopy(second)
    bad["relations"][0]["target"]["key"] = "missing"
    case("reject-missing-reference", _rejected(bad, known), expected=True, scope="reference")
    old_anchor = copy.deepcopy(second)
    old_anchor["relations"].append(
        {
            "key": "late-edge",
            "kind": "plan.has_intent",
            "anchor": example["expected_reading"]["P1"],
            "source": example["expected_reading"]["P1"],
            "target": {"local": "B2"},
            "fields": {},
        }
    )
    case(
        "reject-edge-added-to-old-anchor",
        _rejected(old_anchor, known),
        expected=True,
        scope="immutable declaration",
    )
    bad = copy.deepcopy(second)
    bad["relations"][0]["kind"] = "plan.has_intent"
    case("reject-wrong-endpoint-kind", _rejected(bad, known), expected=True, scope="role")
    missing_member = copy.deepcopy(second)
    missing_member["nodes"].append({"key": "E", "kind": "intent", "owner": "task:T", "fields": {"key": "E"}})
    dependency = copy.deepcopy(missing_member["relations"][-1])
    dependency.update({"key": "outside-member", "target": {"local": "E"}})
    missing_member["relations"].append(dependency)
    case(
        "reject-dependency-outside-plan",
        _rejected(missing_member, known),
        expected=True,
        scope="Plan-local scope",
    )
    cycle = copy.deepcopy(second)
    reverse = copy.deepcopy(cycle["relations"][-1])
    reverse.update(
        {
            "key": "reverse-dependency",
            "source": copy.deepcopy(reverse["target"]),
            "target": copy.deepcopy(reverse["source"]),
        }
    )
    cycle["relations"].append(reverse)
    case("reject-plan-cycle", _rejected(cycle, known), expected=True, scope="selected dependency graph")
    bad = copy.deepcopy(second)
    bad["relations"].append(copy.deepcopy(bad["relations"][-1]))
    bad["relations"][-1]["key"] = "duplicate-dependency"
    case("reject-duplicate-dependency", _rejected(bad, known), expected=True, scope="Plan-local scope")
    bad = copy.deepcopy(second)
    bad["nodes"][-1]["fields"]["display_order"] = ["A", "B", "C", "C"]
    case("reject-incomplete-order", _rejected(bad, known), expected=True, scope="Plan membership")
    descriptor_rejected = False
    try:
        _validate(second, known, command="describe")
    except ValueError:
        descriptor_rejected = True
    case(
        "descriptive-writer-cannot-create-plan",
        descriptor_rejected,
        expected=True,
        scope="writer restriction",
    )
    case(
        "same-body-new-nonce-changes-occurrence",
        _digest(first) != _digest({**first, "nonce": "different"}),
        expected=True,
        scope="occurrence identity",
    )

    reachable = _reachable_cuts()
    cut_judgments = []
    for a, b in itertools.product(range(4), repeat=2):
        cut = (a, b)
        expected = cut in reachable
        observed = _cut_consistent(cut)
        _require(observed == expected, "cut closure differs from interleaving oracle")
        cut_judgments.append({"cut": cut, "expected": expected, "observed": observed})
    case(
        "individually-valid-prefix-can-split-joint-commit",
        (2, 1) not in reachable,
        expected=True,
        scope="G01",
    )
    read_reachable = _reachable_read_cuts()
    read_judgments = []
    for a, b in itertools.product(range(3), repeat=2):
        read_cut = (a, b)
        expected = read_cut in read_reachable
        observed = _read_cut_consistent(read_cut)
        _require(observed == expected, "read witness differs from commit interleaving oracle")
        read_judgments.append({"cut": read_cut, "expected": expected, "observed": observed})
    case(
        "a-read-b1-cannot-use-b0-as-same-state-cut",
        (2, 1) not in read_reachable,
        expected=True,
        scope="G01 read witness",
    )
    case(
        "read-only-witness-need-not-advance-b-history",
        (2, 2) in read_reachable,
        expected=True,
        scope="G01 proposed rule",
    )
    changes: list[tuple[str, str | None, str]] = [("plan", "old", "P2"), ("plan", "old", "P3")]
    forward = _head_changes({"plan": "old"}, changes, weakened=frozenset({"slot"}))
    backward = _head_changes({"plan": "old"}, list(reversed(changes)), weakened=frozenset({"slot"}))
    case("duplicate-slot-interpretation-depends-on-order", forward != backward, expected=True, scope="G02")
    slot_rejected = False
    try:
        _head_changes({"plan": "old"}, changes)
    except ValueError:
        slot_rejected = True
    case("refined-rule-rejects-duplicate-slot", slot_rejected, expected=True, scope="G02 proposed rule")
    case(
        "disjoint-slot-order-has-same-state",
        _head_changes({}, [("A", None, "x"), ("B", None, "y")]),
        expected={"A": "x", "B": "y"},
        scope="head operation",
    )
    descriptive = copy.deepcopy(second)
    descriptive["nodes"] = [
        {"key": "annotation", "kind": "annotation", "owner": "task:T", "fields": {"text": "A note"}}
    ]
    descriptive["relations"] = []
    descriptive["head_changes"] = []
    registry = {kind: frozenset({"domain"}) for kind in _KINDS}
    registry["annotation"] = frozenset({"describe"})
    appended = _validate(descriptive, known, command="describe", registry=registry)
    case(
        "new-descriptive-kind-with-trusted-definition",
        len(appended),
        expected=1,
        scope="X01 restricted subset",
    )
    old_plan, new_plan = example["expected_reading"]["P1"], example["expected_reading"]["P2"]
    selected_pairs = _selected_pairs(example, new_plan)
    unfiltered = _selected_pairs(example, new_plan, weakened=frozenset({"plan-anchor"}))
    case("selected-plan-has-own-three-dependencies", len(selected_pairs), expected=3, scope="Plan anchor")
    case(
        "merging-plan-versions-changes-neighborhood",
        unfiltered != selected_pairs,
        expected=True,
        scope="Plan anchor",
    )
    left: dict[str, Any] = {
        "record": "wrapper-1",
        "value": {"content": "same", "path": "report", "role": "answer"},
    }
    right = {**left, "record": "wrapper-2"}
    case(
        "same-value-different-occurrence-stays-same-target",
        _same_target(left, right),
        expected=True,
        scope="value condition",
    )
    changed = {**right, "value": {**right["value"], "role": "attachment"}}
    case(
        "same-content-different-member-role-is-different",
        _same_target(left, changed),
        expected=False,
        scope="value condition",
    )
    old_context = old_plan["commit"] + ":" + old_plan["key"]
    new_context = new_plan["commit"] + ":" + new_plan["key"]
    case(
        "old-call-keeps-original-plan",
        _call_plan(old_context, new_context),
        expected=old_context,
        scope="context condition",
    )
    journal = {"dependency-1", "dependency-2", "failed-review"}
    index = journal - {"failed-review"}
    case(
        "complete-history-does-not-trust-missing-index-row",
        sorted(_query_edges(journal, index, "complete") or set()),
        expected=sorted(journal),
        scope="index model",
    )
    case(
        "partial-history-cannot-claim-complete-query",
        _query_edges(journal, index, "local"),
        expected=None,
        scope="index model",
    )
    available = {"A", "captured-B", "later-B", "C"}
    granted = {"A", "captured-B"}
    case(
        "connectivity-does-not-grant-private-records",
        sorted(_disclose(available, granted, available)),
        expected=sorted(granted),
        scope="disclosure condition",
    )

    all_pairs = list(itertools.permutations(range(4), 2))
    dag_count = 0
    for mask in range(1 << len(all_pairs)):
        pairs = [pair for index, pair in enumerate(all_pairs) if mask & (1 << index)]
        graph: dict[int, set[int]] = {index: set() for index in range(4)}
        for after, before in pairs:
            graph[after].add(before)
        try:
            TopologicalSorter(graph).prepare()
        except CycleError:
            observed = False
        else:
            observed = True
        expected = _acyclic_oracle(4, pairs)
        _require(observed == expected, "DAG check differs from reachability oracle")
        dag_count += observed

    # Sensitivity checks weaken only the indicated abstract predicate.
    mutation_results = [
        {"id": "ignore-schema", "detected": not _rejected(schema_mutation, {}, frozenset({"schema"}))},
        {"id": "ignore-anchor", "detected": not _rejected(old_anchor, known, frozenset({"anchor"}))},
        {
            "id": "ignore-membership",
            "detected": not _rejected(missing_member, known, frozenset({"membership"})),
        },
        {"id": "ignore-cycle", "detected": not _rejected(cycle, known, frozenset({"cycle"}))},
        {
            "id": "ignore-cut-closure",
            "detected": any(
                _cut_consistent((a, b), weakened=frozenset({"cut"})) != ((a, b) in reachable)
                for a, b in itertools.product(range(4), repeat=2)
            ),
        },
        {
            "id": "ignore-read-witness",
            "detected": any(
                _read_cut_consistent((a, b), weakened=frozenset({"read-cut"})) != ((a, b) in read_reachable)
                for a, b in itertools.product(range(3), repeat=2)
            ),
        },
        {"id": "ignore-slot-uniqueness", "detected": slot_rejected and forward["plan"] != "old"},
        {"id": "ignore-plan-anchor", "detected": unfiltered != selected_pairs},
        {
            "id": "use-record-id-for-value-target",
            "detected": not _same_target(left, right, weakened=frozenset({"value"})),
        },
        {
            "id": "rebind-old-call",
            "detected": _call_plan(old_context, new_context, weakened=frozenset({"call"})) != old_context,
        },
        {
            "id": "trust-derived-index",
            "detected": _query_edges(journal, index, "complete", weakened=frozenset({"index"})) != journal,
        },
        {
            "id": "grant-by-connectivity",
            "detected": _disclose(available, granted, available, weakened=frozenset({"grant"})) != granted,
        },
    ]
    writer_weakened = False
    try:
        _validate(second, known, weakened=frozenset({"writer"}), command="describe")
    except ValueError:
        pass
    else:
        writer_weakened = True
    mutation_results.append({"id": "ignore-writer", "detected": writer_weakened})
    _require(all(item["detected"] for item in mutation_results), "a weakened predicate was not distinguished")
    _require(all(item["pass"] for item in cases), "an expected example differed")
    return {
        "cases": cases,
        "cut_judgments": cut_judgments,
        "read_witness_cut_judgments": read_judgments,
        "reachable_read_cuts": sorted(read_reachable),
        "reachable_joint_cuts": sorted(reachable),
        "four_node_directed_graphs": 1 << len(all_pairs),
        "acyclic_graphs": dag_count,
        "mutation_sensitivity": mutation_results,
        "sqlite_atomicity": _sqlite_atomicity(),
    }


def _retained_model(folder: Path) -> dict[str, Any]:
    source = folder.parents[1] / "model_check.py"
    spec = importlib.util.spec_from_file_location("_retained_fairy_design_guards", source)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load the retained standalone guard model")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    result: dict[str, Any] = module._check()  # noqa: SLF001 - Reuse a local standalone design model.
    return {
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "scope": "Retained necessary guards with historical counterexamples; not a G2 parser/implementation.",
        **result,
    }


def main() -> None:
    source = Path(__file__).resolve()
    results = _run(source.parent)
    retained = _retained_model(source.parent)
    if any(name == "astrofairy" or name.startswith("astrofairy.") for name in sys.modules):
        raise RuntimeError("This bounded design model must not import the product")
    receipt = {
        "format": 1,
        "recorded_at": datetime.now(UTC).isoformat(),
        "kind": "executor-g2-p4-bounded-model",
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "python": sys.version,
        "sqlite": sqlite3.sqlite_version,
        "product_runtime_imported": False,
        "independent_verification": False,
        **results,
        "retained_guard_model": retained,
        "limits": "Selected kind/role and necessary predicates, plus small in-memory SQLite transactions. "
        "Not a full model-format parser, complete permissions/domain policies or reachable-state proof. "
        "No production crash, GUI, performance or independent acceptance. G01/G02 proposed guards "
        "are distinguished from the under-specified candidate; no P3 subject is changed.",
    }
    (source.parent / "evidence/model.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    sys.stdout.write(
        json.dumps(
            {
                "cases": len(results["cases"]),
                "cuts": len(results["cut_judgments"]),
                "directed_graphs": results["four_node_directed_graphs"],
                "sqlite_runs": len(results["sqlite_atomicity"]),
            }
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
