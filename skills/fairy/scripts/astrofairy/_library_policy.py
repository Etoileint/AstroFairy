from __future__ import annotations

from copy import deepcopy
from functools import cache
from typing import TYPE_CHECKING, Any

from astrofairy._contracts import (
    NAME,
    canonical,
    content_ref,
    criteria_value,
    criterion_fingerprint,
    object_value,
    parse_json,
    text_value,
)
from astrofairy._errors import FairyError
from astrofairy._graph import Owner, RecordRef, library_slot, model_manifest, validate
from astrofairy._kernel import TaskView
from astrofairy._limits import LIMITS
from astrofairy._package_codec import KINDS, package_value

if TYPE_CHECKING:
    from collections.abc import Callable

    from astrofairy._graph import GraphHistory


def validation_criteria(candidate_ref: str | None = None) -> list[dict[str, Any]]:
    return criteria_value(
        [
            {
                "id": "package-json",
                "description": "Package parses as strict JSON",
                "checker": "json",
                "origin": "policy",
                "basis": "Workshop asset adoption policy",
                "scope": "content",
                "target": candidate_ref,
            },
            {
                "id": "asset-fitness",
                "description": (
                    "Evidence supports the claimed benefit and scope; instructions, inputs, "
                    "dependencies and completion conditions are usable"
                ),
                "checker": "semantic",
                "origin": "policy",
                "basis": "Workshop asset adoption policy",
                "scope": "member",
                "target": "candidate.json",
            },
        ]
    )


class LibraryView:
    """Verified Library quality and user selection at one immutable graph cut."""

    def __init__(
        self, history: GraphHistory, read: Callable[[str], bytes], *, scope: str | None = None
    ) -> None:
        self.history = history
        self._scope = scope
        self._read = read
        self.packages: dict[str, dict[str, Any]] = {}
        self.occurrences: dict[str, list[dict[str, Any]]] = {}
        self._qualities: dict[str, dict[str, Any]] = {}
        self._heads = {
            scope: history.semantic_heads(Owner("library", scope).value()) for scope in ("personal", "team")
        }
        self._sequence = {
            (scope, identity): sequence
            for scope in self._heads
            for identity, sequence in history.sequences(Owner("library", scope).value()).items()
        }
        records = history.records()
        history.consume(len(records))
        heads: dict[str, dict[str, dict[str, str]]] = {}
        for record in records:
            if record["kind"] != "asset.package" or (
                scope is not None and record["owner"].get("scope") != scope
            ):
                continue
            ref = record["value"]["package_ref"]
            raw = read(ref)
            value = package_value(parse_json(raw.decode("utf-8")))
            if canonical(value) != raw or value["scope"] != record["owner"].get("scope"):
                raise FairyError("integrity_failure", "Library package has inconsistent bytes or scope")
            self.packages[ref] = value
            self.occurrences.setdefault(ref, []).append(record["ref"])
        for ref, package in self.packages.items():
            owner = Owner("library", package["scope"])
            if package["scope"] not in heads:
                heads[package["scope"]] = history.semantic_heads(owner.value())
            quality = heads[package["scope"]].get(library_slot("q", {"package_ref": ref}))
            if quality is None:
                raise FairyError("integrity_failure", "A package requires its declared current quality head")
            record = history.record(quality)
            if record["kind"] != "asset.quality":
                raise FairyError("integrity_failure", "A package quality head has the wrong record kind")
            self._qualities[ref] = {**record, "ref": quality}

    def get(self, ref: str) -> dict[str, Any]:
        content_ref(ref, "package reference")
        package = self.packages.get(ref)
        if package is None:
            raise FairyError("missing", "Package is absent from this verified Library cut")
        return deepcopy(package)

    def status(self, ref: str) -> str:
        self.get(ref)
        return str(self._qualities[ref]["value"]["status"])

    def record(self, ref: str) -> dict[str, Any]:
        self.get(ref)
        quality = self._qualities[ref]
        links = [
            edge
            for edge in self.history.relations(anchor=quality["ref"])
            if edge["kind"] == "asset.quality.package"
        ]
        if len(links) != 1 or links[0]["target"] not in self.occurrences[ref]:
            raise FairyError("integrity_failure", "Quality must bind the exact package occurrence")
        target = links[0]["target"]
        return {**self.history.record(target), "ref": target}

    def targets(self, reference: dict[str, Any], role: str) -> list[dict[str, Any]]:
        kind = self.history.record(reference)["kind"]
        return [
            relation["target"]
            for relation in self.history.relations(anchor=reference, kind=kind + "." + role)
        ]

    def head(self, scope: str, name: str) -> str | None:
        refs = [
            ref
            for ref, value in self.packages.items()
            if value["scope"] == scope and value["name"] == name and self.status(ref) in {"trial", "stable"}
        ]
        return (
            max(refs, key=lambda ref: self._sequence[(scope, self._qualities[ref]["ref"]["commit"])])
            if refs
            else None
        )

    def control(self, target: dict[str, Any], entry_key: str | None = None) -> dict[str, Any] | None:
        if "package_ref" in target:
            scope = self.get(target["package_ref"])["scope"]
            prefix = "c.v" if entry_key is None else "a"
            selector = target if entry_key is None else {**target, "entry_key": entry_key}
        else:
            scope = target["scope"]
            prefix, selector = "c.f", target
        if self._scope is not None and scope != self._scope:
            raise FairyError("forbidden", "Control target is outside this Library read context")
        return deepcopy(self._heads[scope].get(library_slot(prefix, selector)))

    def selectable(self, ref: str) -> bool:
        package = self.get(ref)
        if self.status(ref) not in {"trial", "stable"}:
            return False
        for target in ({"scope": package["scope"], "name": package["name"]}, {"package_ref": ref}):
            head = self.control(target)
            if head is not None and self.history.record(head)["value"]["decision"] == "disable":
                return False
        return True

    def governance(self, scope: str | None, kind: str | None) -> list[dict[str, Any]]:
        if scope is not None and scope not in {"personal", "team"}:
            raise FairyError("invalid", "Unknown Library scope")
        if kind is not None and kind not in KINDS:
            raise FairyError("invalid", "Unknown asset kind")
        families = sorted({(value["scope"], value["name"]) for value in self.packages.values()})
        result = []
        for family_scope, name in families:
            if scope is not None and family_scope != scope:
                continue
            ref = self.head(family_scope, name)
            if ref is None or not self.selectable(ref):
                continue
            value = self.get(ref)
            if kind is None or value["kind"] == kind:
                result.append(
                    {
                        **value,
                        "ref": ref,
                        "status": self.status(ref),
                        "requires_host_judgment": not bool(value.get("applicability")),
                    }
                )
        return result

    def applied_policy(self) -> dict[str, Any]:
        sources = []
        uncertain = False
        for package in self.governance(None, "profile"):
            for entry in package["content"]["entries"]:
                if entry["nature"] != "standing_user_instruction" or entry["key"] != "plan_confirmation":
                    continue
                control = self.control({"package_ref": package["ref"]}, entry["key"])
                if control is None:
                    continue
                record = self.history.record(control)
                if record["value"]["decision"] != "activate":
                    continue
                if any(package.get("applicability", {}).values()) or any(entry["applicability"].values()):
                    uncertain = True
                    continue
                sources.append(
                    {
                        "activation": control,
                        "package": self.record(package["ref"])["ref"],
                        "entry": entry,
                        "value": record["value"]["value"],
                    }
                )
        conflicting = any(
            a["entry"]["key"] == b["entry"]["key"] and a["entry"]["guidance"] != b["entry"]["guidance"]
            for a in sources
            for b in sources
        )
        return {
            "policy": "skip"
            if sources
            and not conflicting
            and not uncertain
            and all(item["value"] == "skip" for item in sources)
            else "require",
            "sources": sources,
        }

    def metadata(self, ref: str) -> dict[str, Any]:
        package = self.get(ref)
        return {key: package[key] for key in ("name", "scope", "kind", "summary", "tags", "version")} | {
            "ref": ref,
            "status": self.status(ref),
            "selectable": self.selectable(ref),
            "quality": deepcopy(self._qualities[ref]["ref"]),
            "family_control": self.control({"scope": package["scope"], "name": package["name"]}),
            "version_control": self.control({"package_ref": ref}),
            "entry_controls": {
                entry["key"]: self.control({"package_ref": ref}, entry["key"])
                for entry in package["content"]["entries"]
            }
            if package["kind"] == "profile"
            else {},
        }

    def controls(self) -> list[dict[str, Any]]:
        return [
            {key: deepcopy(record[key]) for key in ("ref", "kind", "value")}
            for record in self.selection_records()
            if record["kind"] in {"asset.choice", "asset.activation"}
        ]

    def selection_records(self) -> list[dict[str, Any]]:
        references = {
            canonical(ref): ref
            for scope, heads in self._heads.items()
            if self._scope is None or scope == self._scope
            for ref in heads.values()
        }
        for ref in self.packages:
            reference = self.record(ref)["ref"]
            references[canonical(reference)] = reference
        return [
            {**record, "ref": ref}
            for ref in references.values()
            if (record := self.history.record(ref))["kind"]
            in {"asset.package", "asset.quality", "asset.choice", "asset.activation"}
        ]

    def source_command(self, reference: dict[str, Any]) -> dict[str, Any]:
        sources = self.targets(reference, "based_on")
        if len(sources) != 1:
            raise FairyError("integrity_failure", "Library user decision requires its exact original command")
        source = self.history.record(sources[0])
        if source["kind"] != "content":
            raise FairyError("integrity_failure", "Library user command must be immutable content")
        raw = self._read(source["value"]["ref"])
        operation = control_operation(self.history.record(reference)["kind"])
        command = control_command(operation, parse_json(raw.decode("utf-8")))
        if canonical(command) != raw:
            raise FairyError("integrity_failure", "Library user command is not canonical original input")
        return command


def validation_state(
    history: GraphHistory,
    read: Callable[[str], bytes],
    task: str,
    ref: str,
    checker_contracts: dict[str, str] | None = None,
) -> tuple[TaskView, list[dict[str, Any]]]:
    state = TaskView.from_history(history, task, read)
    if checker_contracts is not None:
        state.checker_contracts = checker_contracts
        state.live_checkers = True
    if state.outcome != "complete" or not state.complete() or state.snapshot is None:
        raise FairyError("not_ready", "Adoption requires completed validation of this exact package")
    candidate = next(
        (
            m
            for m in state.snapshot["members"]
            if m["path"] == "candidate.json" and m["ref"] == ref and m["role"] == "candidate"
        ),
        None,
    )
    if candidate is None or "candidate" not in state.spec.get("required_roles", []):
        raise FairyError("not_ready", "Validation must retain the exact candidate member and role")
    required = validation_criteria(ref)
    actual = {item["id"]: item for item in state.spec["criteria"]}
    if any(actual.get(item["id"]) != item for item in required):
        raise FairyError("not_ready", "Validation must retain its complete adoption policy")
    if ref not in state.assets:
        raise FairyError("not_ready", "Validation must be created for the exact pinned candidate")
    selected: list[dict[str, Any]] = []
    for criterion in required:
        target = (
            {"scope": "content", "ref": ref}
            if criterion["id"] == "package-json"
            else {"scope": "member", "member": candidate}
        )
        matches = [
            review
            for review in state.active_reviews()
            if review["criterion"] == criterion["id"]
            and review["criterion_fingerprint"] == criterion_fingerprint(criterion)
            and review["verdict"] == "pass"
            and review["target"] == target
        ]
        if not matches:
            raise FairyError("not_ready", "Policy reviews must bind exact candidate content and member")
        selected.extend(review["id"] for review in matches)
    if any(
        f["criterion"] in {c["id"] for c in required} and f["criterion_required"]
        for f in state.unresolved_failures()
    ):
        raise FairyError("not_ready", "Candidate policy failures remain unresolved")
    return state, selected


@cache
def control_kinds() -> frozenset[str]:
    return frozenset(model_manifest()["policies"]["library_user_controls"])


@cache
def control_operation(kind: str) -> str:
    entry = model_manifest()["policies"]["library_user_controls"].get(kind)
    if entry is None:
        raise FairyError("invalid", "Unknown Library user control kind")
    return str(entry["operation"])


CONTROL_FIELDS = {
    "assets.choice": ({"target", "decision", "text", "expected_control"}, {"message_id"}),
    "assets.disclosure": (
        {"op", "offer_ref", "decision", "privacy", "text", "message_id", "expected_control"},
        set(),
    ),
    "assets.activate": (
        {"package", "entry_key", "decision", "value", "text", "expected_control"},
        {"message_id"},
    ),
}


def control_command(operation: str, value: Any) -> dict[str, Any]:
    body = object_value(value)
    if operation not in CONTROL_FIELDS:
        raise FairyError("invalid", "Unknown Library control adapter")
    required, optional = CONTROL_FIELDS[operation]
    if (
        required - body.keys()
        or body.keys() - required - optional - {"op"}
        or body.get("op", operation) != operation
    ):
        raise FairyError("invalid", "Library control fields do not match their closed adapter")
    result = {"op": operation, **deepcopy(body)}
    result["decision"] = text_value(body["decision"], "Library decision")
    result["text"] = text_value(body["text"], "original user decision")
    expected = body["expected_control"]
    result["expected_control"] = None if expected is None else RecordRef.parse(expected).value()
    if "message_id" in body:
        identity = text_value(body["message_id"], "user message identity")
        if not NAME.fullmatch(identity):
            raise FairyError("invalid", "Library message identity must be a stable machine name")
        result["message_id"] = identity
    if operation == "assets.choice":
        validate("FamilyOrPackage", body["target"])
        if result["decision"] not in {"enable", "disable"}:
            raise FairyError("invalid", "Library choice must enable or disable")
    elif operation == "assets.disclosure":
        validate("DisclosureCommand", result)
        result["offer_ref"] = content_ref(body["offer_ref"], "disclosure Offer")
    else:
        result["value"] = text_value(body["value"], "confirmation policy value")
        result["package"] = content_ref(body["package"], "activation package")
        result["entry_key"] = text_value(body["entry_key"], "profile entry key")
        if (
            not NAME.fullmatch(result["entry_key"])
            or result["decision"] not in {"activate", "revoke"}
            or result["value"] not in {"skip", "require"}
        ):
            raise FairyError("invalid", "Activation must bind an exact entry and explicit control value")
    if len(canonical(result)) > LIMITS.command_json_bytes:
        raise FairyError("limit", "Library control exceeds its canonical command byte budget")
    return result
