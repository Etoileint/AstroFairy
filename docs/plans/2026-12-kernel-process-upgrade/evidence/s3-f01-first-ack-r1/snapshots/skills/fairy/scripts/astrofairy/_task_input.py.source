from __future__ import annotations

from typing import Any

from astrofairy._contracts import canonical
from astrofairy._errors import FairyError
from astrofairy._graph import RecordRef, validate_command


def input_roles(command: dict[str, Any]) -> dict[str, dict[str, Any]]:
    command = validate_command(command)
    if command["op"] != "answer":
        raise FairyError("invalid", "InputCodec accepts only user answer commands")
    roles = {}
    if command.get("reply_to") is not None:
        roles["reply_to"] = RecordRef.parse(command["reply_to"]).value()
    decision = command.get("decision")
    if decision is not None:
        target = decision["target"]
        for field in ("task", "agreement", "plan"):
            if target.get(field) is not None:
                roles["about_" + field] = RecordRef.parse(target[field]).value()
        roles["confirmation_epoch"] = RecordRef.parse(decision["expected_confirmation_epoch"]).value()
    return roles


def input_value(command: dict[str, Any], content: str) -> dict[str, Any]:
    input_roles(command)
    decision = command.get("decision")
    return {
        "message_id": command["message_id"],
        "kind": command["kind"],
        "text": command["text"],
        "action": None if decision is None else decision["action"],
        "scope": None if decision is None else decision["scope"],
        "canonical_input_ref": content,
    }


def verify_input(command: dict[str, Any], value: dict[str, Any], roles: dict[str, dict[str, Any]]) -> None:
    if canonical(input_value(command, value["canonical_input_ref"])) != canonical(value) or canonical(
        input_roles(command)
    ) != canonical(roles):
        raise FairyError("integrity_failure", "InputCodec bytes and typed input relations disagree")
