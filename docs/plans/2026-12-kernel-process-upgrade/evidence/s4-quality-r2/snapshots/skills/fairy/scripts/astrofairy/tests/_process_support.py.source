from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from astrofairy._contracts import ResourcePolicy
from astrofairy._graph import Commit, CommitAuthority, Owner, RecordRef, model_identity, parse_commit
from astrofairy._kernel import TaskView
from astrofairy._sources import capture_source

if TYPE_CHECKING:
    from astrofairy._store import Store


def record(owner: Owner, key: str, kind: str, value: dict[str, Any]) -> dict[str, Any]:
    return {"key": key, "owner": owner.value(), "kind": kind, "format": 1, "value": value}


def relation(
    key: str, kind: str, anchor: str, target: dict[str, Any], *, source: dict[str, Any] | None = None
) -> dict[str, Any]:
    return {
        "key": key,
        "kind": kind,
        "format": 1,
        "anchor": {"local": anchor},
        "source": {"local": anchor} if source is None else source,
        "target": target,
        "value": {},
    }


def change(
    store: Store,
    owners: tuple[Owner, ...],
    records: list[dict[str, Any]],
    relations: list[dict[str, Any]] | None = None,
    heads: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    history = store.graph()
    footprints = []
    for owner in owners:
        head = history.head(owner.value())
        footprints.append(
            {
                "owner": owner.value(),
                "access": "write",
                "expected_head": head,
                "next_seq": 1 if head is None else head["seq"] + 1,
            }
        )
    return {
        "format": 1,
        "model": model_identity(),
        "store": store.store_id,
        "nonce": uuid.uuid4().hex,
        "footprints": footprints,
        "records": records,
        "relations": [] if relations is None else relations,
        "heads": [] if heads is None else heads,
    }


def save(
    store: Store,
    body: dict[str, Any],
    *,
    writers: tuple[str, ...],
    write: tuple[Owner, ...],
    read: tuple[Owner, ...] = (),
    refs: tuple[RecordRef, ...] = (),
) -> Commit:
    permit = CommitAuthority(frozenset(writers), frozenset(read), frozenset(write), frozenset(refs))
    return store.commit(lambda _history: parse_commit(body), authority=permit)


def start_records(
    owner: Owner, *, prefix: str = ""
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    created, agreement, criterion = prefix + "created", prefix + "agreement", prefix + "criterion"
    resources = ResourcePolicy().snapshot()
    records = [
        record(
            owner,
            created,
            "task.created",
            {
                "request": "Synthetic graph component",
                "effects": ["reason", "read"],
                "resources": resources,
                "initial_policy": "require",
            },
        ),
        record(
            owner,
            agreement,
            "agreement",
            {
                "goal": "Preserve exact facts",
                "assumptions": [],
                "required_roles": [],
                "resources": resources,
                "effects": ["reason", "read"],
                "provisional": False,
                "governance_scope": [],
            },
        ),
        record(
            owner,
            criterion,
            "criterion",
            {
                "id": "faithful",
                "description": "Retain exact values and provenance",
                "checker": "semantic",
                "parameters": {},
                "origin": "user",
                "required": True,
                "basis": "Synthetic component fixture",
                "scope": "collection",
                "target": None,
            },
        ),
    ]
    relations = [
        relation(prefix + "initial", "task.created.initial_agreement", created, {"local": agreement}),
        relation(prefix + "criterion-link", "agreement.criterion", agreement, {"local": criterion}),
    ]
    heads = [
        {
            "owner": owner.value(),
            "slot": slot,
            "expected": None,
            "next": {"local": key},
            "basis": [{"local": created}],
        }
        for slot, key in [("task.agreement", agreement), ("task.confirmation_policy", created)]
    ]
    return records, relations, heads


def start(store: Store, owner: Owner) -> Commit:
    records, relations, heads = start_records(owner)
    return save(store, change(store, (owner,), records, relations, heads), writers=("start",), write=(owner,))


def plan(store: Store, owner: Owner, agreement: RecordRef, *, count: int = 3) -> Commit:
    intents = [
        record(
            owner,
            f"intent-{number}",
            "intent",
            {"key": f"step-{number}", "intention": f"Inspect observation {number}"},
        )
        for number in range(count)
    ]
    declaration = record(
        owner,
        "plan",
        "plan",
        {"reason": "Synthetic component plan", "order": [f"step-{number}" for number in range(count)]},
    )
    relations = [
        relation("agreement-link", "plan.agreement", "plan", agreement.value()),
        *[
            relation(f"member-{number}", "plan.has_intent", "plan", {"local": f"intent-{number}"})
            for number in range(count)
        ],
    ]
    previous = store.graph().semantic_heads(owner.value()).get("task.plan")
    heads = [
        {
            "owner": owner.value(),
            "slot": "task.plan",
            "expected": previous,
            "next": {"local": "plan"},
            "basis": [agreement.value()],
        }
    ]
    return save(
        store,
        change(store, (owner,), [declaration, *intents], relations, heads),
        writers=("plan",),
        write=(owner,),
    )


def captured_pair(store: Store) -> dict[str, Any]:
    source, child = Owner("task", uuid.uuid4().hex), Owner("task", uuid.uuid4().hex)
    created = start(store, source)
    closed = save(
        store,
        change(
            store,
            (source,),
            [
                record(
                    source,
                    "closed",
                    "outcome",
                    {"outcome": "cancelled", "note": "Synthetic source; no external effect"},
                )
            ],
            heads=[
                {
                    "owner": source.value(),
                    "slot": "task.outcome",
                    "expected": None,
                    "next": {"local": "closed"},
                    "basis": [created.reference("created").value()],
                }
            ],
        ),
        writers=("close",),
        write=(source,),
    )
    history = store.graph()
    captured = history.close([{"owner": source.value(), "head": history.head(source.value())}])
    cut = {
        "format": 1,
        "store": store.store_id,
        "model": model_identity(),
        "heads": [{"owner": source.value(), "head": captured.head(source.value())}],
        "proof": captured.proof(),
    }
    view = TaskView.from_history(captured, source.key, store.get)
    captured_value, document = capture_source(
        store.home,
        view,
        {
            "checker_contracts": {},
            "issues": view.issues(),
            "unresolved_failures": view.unresolved_failures(),
            "acceptance_complete": view.complete(),
        },
    )
    child_records, links, heads = start_records(child, prefix="child-")
    records = [
        *child_records,
        record(
            source,
            "decision",
            "learning.decision",
            {"decision": "maintain", "note": "", "basis": "Synthetic shared-commit fixture"},
        ),
        record(
            child,
            "capture",
            "source.captured",
            captured_value,
        ),
    ]
    links.extend(
        [
            relation(
                "capture-source",
                "source.captured.captured_from",
                "capture",
                created.reference("created").value(),
            ),
            relation("child-input", "task.created.captured_source", "child-created", {"local": "capture"}),
            relation("decision-input", "learning.decision.captured_from", "decision", {"local": "capture"}),
            relation("decision-child", "learning.decision.creates", "decision", {"local": "child-created"}),
        ]
    )
    shared = save(
        store,
        change(store, (source, child), records, links, heads),
        writers=("start", "learn"),
        write=(source, child),
    )
    return {
        "source": source,
        "child": child,
        "source_created": created,
        "closed": closed,
        "shared": shared,
        "document": document,
        "captured_cut": cut,
    }
