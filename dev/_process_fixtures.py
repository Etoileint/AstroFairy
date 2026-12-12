from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    from astrofairy import Workshop


def ready(workshop: Workshop, task: str) -> None:
    packet = workshop.next(task)
    if packet["provisional"]:
        workshop.submit(
            task,
            {
                "op": "revise",
                "expected_agreement": packet["agreement"],
                "goal": packet["goal"],
                "criteria": packet["criteria"],
                "reason": "Refine the explicit synthetic acceptance task",
            },
        )
    state = workshop.state(task)
    if state.plan is None:
        workshop.submit(
            task,
            {
                "op": "plan",
                "expected_agreement": state.agreement,
                "base_plan": state.plan_head,
                "reason": "Explicit synthetic acceptance plan",
                "intents": [{"key": "produce", "intention": "Produce the specified fixture"}],
                "order": ["produce"],
                "dependencies": [],
            },
        )
    state = workshop.state(task)
    if state.plan is None:
        raise RuntimeError("Fixture plan was not established")
    if not state.confirmation_satisfied:
        workshop.submit(
            task,
            {
                "op": "answer",
                "kind": "decision",
                "message_id": "fixture-accept-" + str(state.seq),
                "text": "Controlled fixture approves this exact agreement and plan",
                "decision": {
                    "action": "accept",
                    "scope": "brief",
                    "target": {"agreement": state.agreement, "plan": state.plan["ref"]},
                    "expected_confirmation_epoch": state.confirmation_epoch,
                },
            },
        )


def produce(workshop: Workshop, task: str, text: str, path: str) -> dict[str, Any]:
    call = workshop.submit(
        task,
        {
            "op": "request",
            "purpose": "Produce fixture bytes",
            "expected_context": workshop.state(task).context,
        },
    )
    result = workshop.submit(task, {"op": "report", "call": call["call"], "text": text, "path": path})
    return cast("dict[str, Any]", result["outputs"][0])


def publish(workshop: Workshop, task: str, outputs: list[dict[str, Any]]) -> None:
    workshop.submit(
        task,
        {
            "op": "publish",
            "expected_context": workshop.state(task).context,
            "members": [
                {**{k: item[k] for k in ("ref", "path", "bytes", "media_type")}, "role": "report"}
                for item in outputs
            ],
        },
    )


def finish(workshop: Workshop, task: str, criterion: str = "goal") -> dict[str, Any]:
    workshop.submit(task, {"op": "check", "expected_context": workshop.state(task).context})
    workshop.submit(
        task,
        {
            "op": "review",
            "expected_context": workshop.state(task).context,
            "criterion": criterion,
            "verdict": "pass",
            "basis": "Controlled comparison of specified fixture bytes, no model or human identity claim",
        },
    )
    result = workshop.submit(
        task, {"op": "close", "outcome": "complete", "expected_context": workshop.state(task).context}
    )
    if result.get("delivery", {}).get("state") != "validated":
        raise RuntimeError("Fixture did not produce a validated delivery")
    return cast("dict[str, Any]", result["delivery"])
