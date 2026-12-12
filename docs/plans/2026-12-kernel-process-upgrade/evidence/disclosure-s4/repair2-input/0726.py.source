from __future__ import annotations

from copy import deepcopy
from typing import TYPE_CHECKING, Any

from astrofairy._contracts import (
    NAME,
    canonical,
    content_ref,
    digest,
    integer,
    object_value,
    parse_json,
    strings,
    text_value,
)
from astrofairy._errors import FairyError
from astrofairy._graph import RecordRef
from astrofairy._limits import LIMITS

if TYPE_CHECKING:
    from collections.abc import Callable

PACKAGE_FORMAT = 2
BUNDLE_FORMAT = 2
PROFILE_FORMAT = 1

KINDS = frozenset({"workflow", "guide", "profile", "case", "constraint", "tool-spec"})
_PROPOSAL_FIELDS = {"name", "scope", "kind", "summary", "tags", "content", "evidence"}
_KNOWLEDGE_FIELDS = {"applicability", "dependencies", "invalidation"}


def _fields(value: Any, required: set[str], optional: set[str] | None = None) -> dict[str, Any]:
    body = object_value(value)
    if required - body.keys() or body.keys() - required - (optional or set()):
        raise FairyError("invalid", "Package fields do not match their closed contract")
    return body


def _name(value: Any, label: str) -> str:
    name = text_value(value, label)
    if not NAME.fullmatch(name):
        raise FairyError("invalid", "Package identifiers must be stable machine names")
    return name


def _applicability(value: Any) -> dict[str, Any]:
    body = _fields(value, set(), {"use_when", "avoid_when"})
    return {key: strings(body[key], "applicability condition") for key in body}


def _evidence(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list) or not value:
        raise FairyError("invalid", "A package requires typed provenance evidence")
    result = []
    seen: set[str] = set()
    for raw in value:
        item = object_value(raw)
        kind = text_value(item.get("type"), "evidence type")
        if kind not in {"external", "local"}:
            raise FairyError("invalid", "Evidence must be explicitly local or external")
        _fields(item, {"id", "type", "note", "source" if kind == "external" else "records"})
        identity = _name(item["id"], "evidence id")
        if identity in seen:
            raise FairyError("invalid", "Evidence ids must be unique within their package")
        seen.add(identity)
        normalized: dict[str, Any] = {
            "id": identity,
            "type": kind,
            "note": text_value(item["note"], "evidence note"),
        }
        if kind == "external":
            normalized["source"] = text_value(item["source"], "external evidence source")
        else:
            refs = item["records"]
            if not isinstance(refs, list) or not refs:
                raise FairyError("invalid", "Local evidence requires exact sealed record references")
            values = {canonical(RecordRef.parse(ref).value()): RecordRef.parse(ref).value() for ref in refs}
            normalized["records"] = [values[key] for key in sorted(values)]
        result.append(normalized)
    return result


def _profile(value: Any, evidence: list[dict[str, Any]]) -> dict[str, Any]:
    body = _fields(value, {"format", "entries"})
    if (
        type(body["format"]) is not int
        or body["format"] != PROFILE_FORMAT
        or not isinstance(body["entries"], list)
    ):
        raise FairyError("invalid", "Profiles require structured format 1 entries")
    available = {item["id"] for item in evidence}
    keys: set[str] = set()
    entries = []
    for raw in body["entries"]:
        entry = _fields(raw, {"key", "guidance", "applicability", "evidence_ids", "nature"})
        key = _name(entry["key"], "profile entry key")
        nature = text_value(entry["nature"], "profile instruction nature")
        if key in keys or nature not in {"recommendation", "standing_user_instruction"}:
            raise FairyError("invalid", "Profile entry keys and instruction nature must be explicit")
        keys.add(key)
        ids = strings(entry["evidence_ids"], "profile evidence id")
        if len(set(ids)) != len(ids) or not set(ids).issubset(available):
            raise FairyError("invalid", "Profile evidence must name unique entries in the same package")
        entries.append(
            {
                "key": key,
                "guidance": text_value(entry["guidance"], "profile guidance", LIMITS.asset_content_bytes),
                "applicability": _applicability(entry["applicability"]),
                "evidence_ids": ids,
                "nature": nature,
            }
        )
    return {"format": PROFILE_FORMAT, "entries": entries}


def proposal_value(value: Any) -> dict[str, Any]:
    body = _fields(value, _PROPOSAL_FIELDS, _KNOWLEDGE_FIELDS)
    if len(canonical(body)) > LIMITS.blob_bytes:
        raise FairyError("limit", "Package proposal exceeds its canonical byte budget")
    scope = text_value(body["scope"], "package scope")
    kind = text_value(body["kind"], "package kind")
    if scope not in {"personal", "team"} or kind not in KINDS:
        raise FairyError("invalid", "Invalid package scope or kind")
    evidence = _evidence(body["evidence"])
    content = body["content"]
    if kind == "profile":
        content = _profile(content, evidence)
    elif kind == "workflow":
        workflow = object_value(content)
        steps = workflow.get("steps")
        if not isinstance(steps, list) or not steps:
            raise FairyError("invalid", "A workflow requires steps and completion conditions")
        for raw in steps:
            step = object_value(raw)
            text_value(step.get("instruction"), "workflow instruction")
            text_value(step.get("done"), "workflow completion condition")
    else:
        content = text_value(content, "package content", LIMITS.asset_content_bytes)
    result = {
        "name": _name(body["name"], "package name"),
        "scope": scope,
        "kind": kind,
        "summary": text_value(body["summary"], "package summary", LIMITS.asset_summary_bytes),
        "tags": strings(body["tags"], "package tags"),
        "content": deepcopy(content),
        "evidence": evidence,
    }
    if "applicability" in body:
        applicability = _applicability(body["applicability"])
        if not any(applicability.values()):
            raise FairyError("invalid", "Package applicability requires a condition")
        result["applicability"] = applicability
    for key in ("dependencies", "invalidation"):
        if key in body:
            result[key] = strings(body[key], "package " + key)
    if len(canonical(result)) > LIMITS.blob_bytes:
        raise FairyError("limit", "Package exceeds its canonical byte budget")
    return result


def package_value(value: Any) -> dict[str, Any]:
    body = _fields(value, _PROPOSAL_FIELDS | {"format", "version", "base"}, _KNOWLEDGE_FIELDS)
    if type(body["format"]) is not int or body["format"] != PACKAGE_FORMAT:
        raise FairyError("invalid", "Only canonical package format 2 is accepted")
    result = proposal_value({key: body[key] for key in body if key not in {"format", "version", "base"}})
    result.update(
        format=PACKAGE_FORMAT,
        version=integer(body["version"], "package version", 1),
        base=None if body["base"] is None else content_ref(body["base"], "package base"),
    )
    if len(canonical(result)) > LIMITS.blob_bytes:
        raise FairyError("limit", "Package exceeds its canonical byte budget")
    return result


def local_references(package: dict[str, Any]) -> list[dict[str, str]]:
    refs = {
        canonical(reference): reference
        for item in package["evidence"]
        if item["type"] == "local"
        for reference in item["records"]
    }
    return [deepcopy(refs[key]) for key in sorted(refs)]


def bundle_value(value: Any) -> dict[str, Any]:
    body = _fields(value, {"format", "source_ref", "ref", "package"})
    if type(body["format"]) is not int or body["format"] != BUNDLE_FORMAT:
        raise FairyError("invalid", "Only portable bundle format 2 is accepted")
    package = package_value(body["package"])
    ref = content_ref(body["ref"], "transport package reference")
    if ref != digest(canonical(package)):
        raise FairyError("integrity_failure", "Transported package differs from its canonical identity")
    if any(item["type"] != "external" for item in package["evidence"]):
        raise FairyError("permission", "Portable packages cannot carry foreign local proof references")
    return {
        "format": BUNDLE_FORMAT,
        "source_ref": content_ref(body["source_ref"]),
        "ref": ref,
        "package": package,
    }


def share_bundle(
    package: dict[str, Any], source_ref: str, evidence_roots: Callable[[dict[str, Any]], list[str]]
) -> dict[str, Any]:
    original = package_value(package)
    if digest(canonical(original)) != source_ref:
        raise FairyError("integrity_failure", "Sharing requires the original canonical package identity")
    transported = deepcopy(original)
    for item in transported["evidence"]:
        if item["type"] != "local":
            continue
        references = item.pop("records")
        roots = sorted({root for ref in references for root in evidence_roots(ref)})
        item["type"] = "external"
        item["source"] = canonical(
            {
                "format": 1,
                "claim": "sender-declared",
                "package_ref": source_ref,
                "evidence_id": item["id"],
                "record_refs": references,
                "content_refs": roots,
                "locally_verifiable": False,
            }
        ).decode("utf-8")
    result = bundle_value(
        {
            "format": BUNDLE_FORMAT,
            "source_ref": source_ref,
            "ref": digest(canonical(transported)),
            "package": transported,
        }
    )
    if len(canonical(result)) > min(LIMITS.command_json_bytes, LIMITS.blob_bytes):
        raise FairyError("limit", "Sharing Bundle exceeds its complete envelope budget")
    return result


def verify_package(
    record: dict[str, Any],
    relations: list[dict[str, Any]],
    read: Callable[[str], bytes],
    resolve: Callable[[dict[str, Any]], dict[str, Any]],
) -> None:
    raw = read(record["value"]["package_ref"])
    package = package_value(parse_json(raw.decode("utf-8")))
    if raw != canonical(package) or package["scope"] != record["owner"].get("scope"):
        raise FairyError("integrity_failure", "Package bytes or scope disagree with their graph occurrence")
    declared = sorted(canonical(ref) for ref in local_references(package))
    actual = sorted(canonical(item["target"]) for item in relations if item["kind"] == "asset.package.cites")
    if actual != declared:
        raise FairyError("integrity_failure", "Package local evidence disagrees with its typed relations")
    bases = [item["target"] for item in relations if item["kind"] == "asset.package.base"]
    if package["base"] is None:
        if bases:
            raise FairyError("integrity_failure", "A root package cannot declare a typed base")
    else:
        if len(bases) != 1:
            raise FairyError("integrity_failure", "A package base requires its exact typed occurrence")
        base = resolve(bases[0])
        if base["value"]["package_ref"] != package["base"] or base["owner"] != record["owner"]:
            raise FairyError("integrity_failure", "Package base value and occurrence disagree")
        prior = package_value(parse_json(read(package["base"]).decode("utf-8")))
        if prior["name"] != package["name"] or prior["version"] >= package["version"]:
            raise FairyError("integrity_failure", "Package lineage must advance within the same family")
    if record["value"]["origin"] == "imported":
        source = record["value"]["import_source"]
        encoded = read(source["bundle_ref"])
        bundle = bundle_value(parse_json(encoded.decode("utf-8")))
        if (
            encoded != canonical(bundle)
            or bundle["source_ref"] != source["source_ref"]
            or bundle["ref"] != source["transport_ref"]
        ):
            raise FairyError(
                "integrity_failure", "Imported package provenance disagrees with its preserved bundle"
            )
        ignored = {"format", "version", "base"}
        if {k: v for k, v in package.items() if k not in ignored} != {
            k: v for k, v in bundle["package"].items() if k not in ignored
        }:
            raise FairyError("integrity_failure", "Local candidate changed the transported task knowledge")
