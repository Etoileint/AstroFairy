from __future__ import annotations

from typing import TYPE_CHECKING, Any

from astrofairy._contracts import canonical, content_ref, digest, object_value, parse_json
from astrofairy._documents import audit_document, freeze, select
from astrofairy._errors import FairyError
from astrofairy._graph import expand_reference
from astrofairy._kernel import TaskView

if TYPE_CHECKING:
    from pathlib import Path

    from astrofairy._record_codecs import CodecContext


def _assessment(value: Any) -> dict[str, Any]:
    body = object_value(value)
    if set(body) != {"checker_contracts", "issues", "unresolved_failures", "acceptance_complete"}:
        raise FairyError("integrity_failure", "Source assessment has unknown or missing fields")
    contracts = object_value(body["checker_contracts"])
    if set(contracts) - {"content.check", "snapshot.check"}:
        raise FairyError("integrity_failure", "Source assessment has an unknown checker")
    for ref in contracts.values():
        content_ref(ref, "captured checker contract")
    if not isinstance(body["issues"], list) or not isinstance(body["unresolved_failures"], list):
        raise FairyError("integrity_failure", "Source assessment issues must be explicit lists")
    if not isinstance(body["acceptance_complete"], bool):
        raise FairyError("integrity_failure", "Source assessment completion must be explicit")
    return body


def source_payload(historical: TaskView, assessment: dict[str, Any]) -> dict[str, Any]:
    return {
        "task": historical.task,
        "seq": historical.seq,
        "cut": historical.cut,
        "agreement": historical.agreement,
        "plan": historical.plan,
        "confirmation_epoch": historical.confirmation_epoch,
        "spec": historical.spec,
        "inputs": historical.inputs,
        "user_updates": historical.user_updates,
        "feedback": historical.feedback,
        "snapshots": historical.snapshots,
        "outcome": historical.outcome,
        "learning_decisions": historical.learning_decisions,
        **historical.history(),
        "current_assessment": _assessment(assessment),
    }


def capture_source(
    home: Path, historical: TaskView, assessment: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    assessment = _assessment(assessment)
    history = historical.facts.history
    document = freeze(
        home,
        source_payload(historical, assessment),
        task=historical.task,
        deadline=history.deadline,
        budget=history.budget,
    )
    cut = historical.cut
    return (
        {
            "document": document["document"],
            "history_cut": {"heads": cut["heads"], "proof": cut["proof"]},
            "assessment_identity": digest(canonical(assessment)),
            "source": historical.task,
        },
        document,
    )


def verify_source(record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext) -> None:
    if context.budget is not None:
        context.budget.charge("read_records_and_relations")
    identity = canonical(record["ref"])
    if identity in context.verified_sources:
        return
    value = record["value"]
    cut = value["history_cut"]
    source = value["source"]
    if len(cut["heads"]) != 1 or cut["heads"][0]["owner"] != {"type": "task", "id": source}:
        raise FairyError("integrity_failure", "Captured source must declare its exact source task cut")
    if cut["heads"][0]["head"] is None or context.history_at is None:
        raise FairyError("integrity_failure", "Captured source requires a verifiable nonempty source history")
    body = _birth(record, context)
    footprints = [f for f in body["footprints"] if f["owner"] == {"type": "task", "id": source}]
    if len(footprints) != 1 or footprints[0]["expected_head"] != cut["heads"][0]["head"]:
        raise FairyError("integrity_failure", "Source capture must consume its exact birth prestate")
    fixed = context.history_at(cut["heads"])
    if fixed.proof() != cut["proof"]:
        raise FairyError("integrity_failure", "Captured source proof differs from its fixed history")
    links = [r["target"] for r in relations if r["kind"] == "source.captured.captured_from"]
    historical = TaskView.from_history(fixed, source, context.read)
    if links != [historical.created]:
        raise FairyError("integrity_failure", "Captured source does not bind its exact task birth")
    audited = audit_document(
        context.home, value["document"], task=source, deadline=context.deadline, budget=context.budget
    )
    with select(
        context.home,
        value["document"],
        task=source,
        pointer="/current_assessment",
        deadline=context.deadline,
        budget=context.budget,
    ) as (node, _metadata):
        text = node.archive.fragment(node, 0, node.characters)
        assessment = _assessment(parse_json(text))
    if digest(canonical(assessment)) != value["assessment_identity"]:
        raise FairyError("integrity_failure", "Captured assessment differs from its immutable identity")
    if digest(canonical(source_payload(historical, assessment))) != audited["canonical_sha256"]:
        raise FairyError("integrity_failure", "Source document differs from its exact historical projection")
    context.verified_sources.add(identity)


def _birth(record: dict[str, Any], context: CodecContext) -> dict[str, Any]:
    if context.commit_at is None:
        raise FairyError("integrity_failure", "Domain codec requires its authenticated birth batch")
    return context.commit_at(record["ref"]["commit"]).value()


def _roles_at(body: dict[str, Any], reference: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for raw in body["relations"]:
        if raw["anchor"] != {"local": reference["key"]}:
            continue
        rows.append(
            {
                **raw,
                **{
                    key: expand_reference(raw[key], reference["store"], reference["commit"])
                    for key in ("anchor", "source", "target")
                },
            }
        )
    return rows


def verify_learning(record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext) -> None:
    body = _birth(record, context)
    footprints = [f for f in body["footprints"] if f["owner"] == record["owner"]]
    if (
        len(footprints) != 1
        or footprints[0]["access"] != "write"
        or footprints[0]["expected_head"] is None
        or context.history_at is None
    ):
        raise FairyError("integrity_failure", "Learning requires its closed source prestate")
    previous = [{"owner": record["owner"], "head": footprints[0]["expected_head"]}]
    fixed = context.history_at(previous)
    source = TaskView.from_history(fixed, record["owner"]["id"], context.read)
    if source.outcome is None:
        raise FairyError("integrity_failure", "Learning decisions follow the original task lifecycle")
    captures = [r["target"] for r in relations if r["kind"] == "learning.decision.captured_from"]
    children = [r["target"] for r in relations if r["kind"] == "learning.decision.creates"]
    if record["value"]["decision"] != "maintain":
        if captures or children:
            raise FairyError("integrity_failure", "Deferred or no-change learning cannot manufacture a child")
        return
    if len(captures) != 1 or len(children) != 1:
        raise FairyError("integrity_failure", "Maintenance requires one fixed source and one atomic child")
    for ref in (*captures, *children):
        if ref["commit"] != record["ref"]["commit"]:
            raise FairyError(
                "integrity_failure", "Learning source and child must be born in this decision batch"
            )
    capture = {**context.resolve(captures[0]), "ref": captures[0]}
    if capture["kind"] != "source.captured" or capture["value"]["source"] != source.task:
        raise FairyError("integrity_failure", "Learning must capture its own exact source task")
    if capture["value"]["history_cut"] != {"heads": previous, "proof": fixed.proof()}:
        raise FairyError("integrity_failure", "Learning capture differs from the admitted source prestate")
    child = context.resolve(children[0])
    born = [f for f in body["footprints"] if f["owner"] == child["owner"]]
    if (
        child["kind"] != "task.created"
        or len(born) != 1
        or born[0]["access"] != "write"
        or born[0]["expected_head"] is not None
        or born[0]["next_seq"] != 1
    ):
        raise FairyError(
            "integrity_failure", "Maintenance child must be newly created in the same atomic batch"
        )
    child_sources = [
        r["target"] for r in _roles_at(body, children[0]) if r["kind"] == "task.created.captured_source"
    ]
    if captures[0] not in child_sources:
        raise FairyError("integrity_failure", "Maintenance child must pin its immutable captured source")
    verify_source(capture, _roles_at(body, captures[0]), context)
