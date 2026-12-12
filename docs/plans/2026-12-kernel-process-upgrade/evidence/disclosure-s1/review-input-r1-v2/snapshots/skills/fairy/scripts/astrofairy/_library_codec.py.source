from __future__ import annotations

from typing import TYPE_CHECKING, Any

from astrofairy._contracts import canonical, digest, object_value, parse_json
from astrofairy._errors import FairyError
from astrofairy._graph import Owner, expand_reference, library_slot, model_identity, validate
from astrofairy._library_policy import (
    LibraryView,
    control_command,
    control_kinds,
    control_operation,
    validation_criteria,
    validation_state,
)
from astrofairy._limits import LIMITS
from astrofairy._package_codec import bundle_value, package_value, verify_package

if TYPE_CHECKING:
    from astrofairy._graph import GraphHistory
    from astrofairy._record_codecs import CodecContext


def _resolve(reference: dict[str, Any], context: CodecContext) -> dict[str, Any]:
    return {**context.resolve(reference), "ref": reference}


def _birth(record: dict[str, Any], context: CodecContext) -> dict[str, Any]:
    if context.commit_at is None:
        raise FairyError("integrity_failure", "Library codec requires its sealed birth batch")
    return context.commit_at(record["ref"]["commit"]).value()


def _relations(record: dict[str, Any], context: CodecContext) -> list[dict[str, Any]]:
    body = _birth(record, context)
    identity = record["ref"]["commit"]
    return [
        {
            **edge,
            **{
                key: expand_reference(edge[key], body["store"], identity)
                for key in ("anchor", "source", "target")
            },
        }
        for edge in body["relations"]
        if edge["anchor"] == {"local": record["ref"]["key"]}
    ]


def _targets(relations: list[dict[str, Any]], kind: str) -> list[dict[str, Any]]:
    return [edge["target"] for edge in relations if edge["kind"] == kind]


def _before(record: dict[str, Any], context: CodecContext) -> GraphHistory:
    if context.history_at is None:
        raise FairyError("integrity_failure", "Library codec requires an authenticated prestate")
    return context.history_at(
        [
            {"owner": entry["owner"], "head": entry["expected_head"]}
            for entry in _birth(record, context)["footprints"]
        ]
    )


def _package(
    record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext
) -> tuple[dict[str, Any], dict[str, Any]]:
    kind = record["kind"]
    targets = _targets(relations, kind + ".package")
    if len(targets) != 1:
        raise FairyError("integrity_failure", "Library decision requires an exact package occurrence")
    occurrence = _resolve(targets[0], context)
    if occurrence["kind"] != "asset.package" or occurrence["owner"] != record["owner"]:
        raise FairyError("integrity_failure", "Library decision package has a different owner")
    verify_library(occurrence, _relations(occurrence, context), context)
    package = package_value(parse_json(context.read(occurrence["value"]["package_ref"]).decode("utf-8")))
    return occurrence, package


def _validation(record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext) -> None:
    package, _value = _package(record, relations, context)
    tasks = _targets(relations, "asset.validation.task")
    if len(tasks) != 1 or context.history_at is None:
        raise FairyError("integrity_failure", "Validation requires its exact task and history")
    created = _resolve(tasks[0], context)
    owner = Owner("task", created["owner"]["id"])
    cut = record["value"]["validation_cut"]
    footprints = [f for f in _birth(record, context)["footprints"] if f["owner"] == owner.value()]
    expected = (
        [{"owner": owner.value(), "head": footprints[0]["expected_head"]}]
        if len(footprints) == 1 and footprints[0]["access"] == "read"
        else None
    )
    if cut["heads"] != expected or expected is None or expected[0]["head"] is None:
        raise FairyError("integrity_failure", "Validation cut must equal its read-only task precondition")
    fixed = context.history_at(cut["heads"])
    if fixed.proof() != cut["proof"]:
        raise FairyError("integrity_failure", "Validation proof differs from its exact cut")
    view, evidence = validation_state(fixed, context.read, owner.key, package["value"]["package_ref"])
    if view.created != tasks[0] or {canonical(x) for x in evidence} != {
        canonical(x) for x in _targets(relations, "asset.validation.evidence")
    }:
        raise FairyError(
            "integrity_failure", "Validation must retain its exact task birth and passing evidence"
        )


def _verify_selection(view: LibraryView, context: CodecContext) -> None:
    for record in view.selection_records():
        verify_library(record, _relations(record, context), context)


def _quality(record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext) -> None:
    occurrence, package = _package(record, relations, context)
    body = _birth(record, context)
    changes = [
        head
        for head in body["heads"]
        if head["owner"] == record["owner"]
        and head["slot"] == library_slot("q", {"package_ref": occurrence["value"]["package_ref"]})
    ]
    if len(changes) != 1 or changes[0]["next"] != {"local": record["ref"]["key"]}:
        raise FairyError(
            "integrity_failure", "A quality decision must select its exact canonical package head"
        )
    previous = changes[0]["expected"]
    if previous is not None:
        old = _resolve(previous, context)
        verify_library(old, _relations(old, context), context)
    status = record["value"]["status"]
    validation = _targets(relations, "asset.quality.validated_by")
    if status == "candidate":
        if (
            validation
            or occurrence["ref"]["commit"] != record["ref"]["commit"]
            or (previous is not None and context.resolve(previous)["value"]["status"] != "candidate")
        ):
            raise FairyError(
                "integrity_failure", "A candidate is its package birth and cannot reset adopted quality"
            )
        return
    if previous is None:
        raise FairyError("integrity_failure", "Quality transition requires an existing package quality")
    if status == "retired":
        if validation:
            raise FairyError("integrity_failure", "Retirement cannot manufacture validation")
        return
    if len(validation) != 1:
        raise FairyError("integrity_failure", "Adoption requires exact completed validation")
    checked = _resolve(validation[0], context)
    verify_library(checked, _relations(checked, context), context)
    target = _resolve(_targets(_relations(checked, context), "asset.validation.package")[0], context)
    if (
        checked["ref"]["commit"] != record["ref"]["commit"]
        or target["value"]["package_ref"] != occurrence["value"]["package_ref"]
    ):
        raise FairyError(
            "integrity_failure", "Quality and validation must share exact package value and commit"
        )
    before = _before(record, context)
    selected = LibraryView(before, context.read)
    _verify_selection(selected, context)
    current = selected.head(package["scope"], package["name"])
    if current not in {package["base"], occurrence["value"]["package_ref"]}:
        raise FairyError("integrity_failure", "Adopted package base differs from its actual prestate")


def _original_command(
    record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext
) -> dict[str, Any]:
    sources = _targets(relations, record["kind"] + ".based_on")
    if len(sources) != 1:
        raise FairyError("integrity_failure", "Library decision requires one original user command")
    source = _resolve(sources[0], context)
    if (
        source["kind"] != "content"
        or source["owner"] != record["owner"]
        or source["ref"]["commit"] != record["ref"]["commit"]
    ):
        raise FairyError("integrity_failure", "User command must be captured in the decision admission")
    raw = context.read(source["value"]["ref"])
    operation = control_operation(record["kind"])
    command = control_command(operation, parse_json(raw.decode("utf-8")))
    if canonical(command) != raw:
        raise FairyError("integrity_failure", "Library user command must retain canonical original bytes")
    return command


def _control(record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext) -> None:
    command = _original_command(record, relations, context)
    before = LibraryView(_before(record, context), context.read)
    _verify_selection(before, context)
    target = command.get("target", {"package_ref": command.get("package")})
    entry_key = command.get("entry_key")
    scope = before.get(target["package_ref"])["scope"] if "package_ref" in target else target["scope"]
    if record["owner"] != Owner("library", scope).value() or command["expected_control"] != before.control(
        target, entry_key
    ):
        raise FairyError("integrity_failure", "Library user source must match the exact control precondition")
    if entry_key is None:
        expected = {key: command[key] for key in ("decision", "target", "text")}
        prefix, selector = ("c.v" if "package_ref" in target else "c.f"), target
    else:
        package = before.get(command["package"])
        entries = package["content"]["entries"] if package["kind"] == "profile" else []
        if not any(e["key"] == entry_key and e["nature"] == "standing_user_instruction" for e in entries):
            raise FairyError("integrity_failure", "Only a standing user entry can be activated")
        if command["decision"] == "activate" and not before.selectable(command["package"]):
            raise FairyError("integrity_failure", "Activation requires local adopted selectable quality")
        expected = {key: command[key] for key in ("decision", "entry_key", "value", "text")}
        expected["scope"] = "future_tasks"
        prefix, selector = "a", {**target, "entry_key": entry_key}
    if record["value"] != expected:
        raise FairyError("integrity_failure", "Library decision changed its original user command")
    packages = _targets(relations, record["kind"] + ".package")
    wanted = [before.record(target["package_ref"])["ref"]] if "package_ref" in target else []
    if packages != wanted:
        raise FairyError("integrity_failure", "Library decision must bind the exact selected package")
    changes = [
        h
        for h in _birth(record, context)["heads"]
        if h["owner"] == record["owner"] and h["slot"] == library_slot(prefix, selector)
    ]
    if len(changes) != 1 or changes[0]["next"] != {"local": record["ref"]["key"]}:
        raise FairyError("integrity_failure", "Library decision must select its exact control head")


def _disclosure_content(
    reference: dict[str, Any], record: dict[str, Any], context: CodecContext
) -> tuple[bytes, dict[str, Any]]:
    source = _resolve(reference, context)
    if (
        source["kind"] != "content"
        or source["owner"] != record["owner"]
        or reference["commit"] != record["ref"]["commit"]
        or reference["store"] != record["ref"]["store"]
    ):
        raise FairyError("integrity_failure", "Disclosure content must belong to its exact birth batch")
    raw = context.read(source["value"]["ref"])
    if len(raw) > min(LIMITS.blob_bytes, LIMITS.command_json_bytes):
        raise FairyError("limit", "Disclosure content exceeds its existing envelope budget")
    if len(raw) != source["value"]["bytes"] or digest(raw) != source["value"]["ref"]:
        raise FairyError("integrity_failure", "Disclosure content differs from its immutable descriptor")
    return raw, object_value(parse_json(raw.decode("utf-8")))


def disclosure_roots(
    record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext
) -> tuple[list[dict[str, Any]], frozenset[str]]:
    """Extract typed roots only after the closed structural birth contract is checked."""
    validate("Value_asset.disclosure", record["value"])
    if record["kind"] != "asset.disclosure" or record["owner"].get("type") != "library":
        raise FairyError("integrity_failure", "Disclosure requires its Library owner")
    validate("Owner", record["owner"])
    validate("RecordRef", record["ref"])
    expected_roles = {"asset.disclosure." + role for role in ("based_on", "disclosure_offer", "package")}
    if (
        len(relations) != 3
        or {edge["kind"] for edge in relations} != expected_roles
        or any(edge["anchor"] != record["ref"] or edge["source"] != record["ref"] for edge in relations)
    ):
        raise FairyError("integrity_failure", "Disclosure requires exactly its three anchored birth roles")
    targets = {edge["kind"].removeprefix("asset.disclosure."): edge["target"] for edge in relations}
    raw_command, original = _disclosure_content(targets["based_on"], record, context)
    command = control_command(control_operation(record["kind"]), original)
    raw_offer, offer = _disclosure_content(targets["disclosure_offer"], record, context)
    validate("DisclosureOffer", offer)
    if (
        canonical(command) != raw_command
        or canonical(offer) != raw_offer
        or command["offer_ref"] != digest(raw_offer)
        or record["value"] != {key: command[key] for key in ("offer_ref", "decision", "privacy", "text")}
        or offer["store"] != record["ref"]["store"]
        or offer["model"] != model_identity()
        or offer["package"] != targets["package"]
        or offer["package"]["store"] != offer["store"]
        or offer["package"]["commit"] == record["ref"]["commit"]
    ):
        raise FairyError("integrity_failure", "Disclosure Offer and original command disagree")
    package = _resolve(offer["package"], context)
    if package["kind"] != "asset.package" or package["owner"] != record["owner"]:
        raise FairyError("integrity_failure", "Disclosure requires the exact same-owner package occurrence")
    body = _birth(record, context)
    changes = [head for head in body["heads"] if head["next"] == {"local": record["ref"]["key"]}]
    if len(changes) != 1:
        raise FairyError("integrity_failure", "Disclosure must select its exact control head")
    head = changes[0]
    basis = [expand_reference(ref, body["store"], record["ref"]["commit"]) for ref in head["basis"]]
    if (
        head["owner"] != record["owner"]
        or head["slot"] != library_slot("d", {"offer_ref": command["offer_ref"]})
        or head["expected"] != command["expected_control"]
        or len(basis) != 3
        or {canonical(ref) for ref in basis} != {canonical(ref) for ref in targets.values()}
    ):
        raise FairyError("integrity_failure", "Disclosure head must bind original input, Offer and package")
    references = [offer["package"]]
    if command["expected_control"] is not None:
        previous = _resolve(command["expected_control"], context)
        if (
            previous["kind"] != record["kind"]
            or previous["owner"] != record["owner"]
            or previous["value"]["offer_ref"] != command["offer_ref"]
        ):
            raise FairyError("integrity_failure", "Disclosure precondition must be the same Offer control")
        references.append(command["expected_control"])
    return references, frozenset({digest(raw_command), command["offer_ref"], offer["bundle_ref"]})


def _disclosure(record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext) -> None:
    references, _blobs = disclosure_roots(record, relations, context)
    occurrence = _resolve(references[0], context)
    verify_library(occurrence, _relations(occurrence, context), context)
    raw_offer = context.read(record["value"]["offer_ref"])
    offer = object_value(parse_json(raw_offer.decode("utf-8")))
    raw_bundle = context.read(offer["bundle_ref"])
    if len(raw_bundle) > min(LIMITS.command_json_bytes, LIMITS.blob_bytes):
        raise FairyError("limit", "Disclosure Bundle exceeds its whole-envelope budget")
    bundle = bundle_value(parse_json(raw_bundle.decode("utf-8")))
    package_ref = occurrence["value"]["package_ref"]
    if canonical(bundle) != raw_bundle or bundle["source_ref"] != package_ref:
        raise FairyError("integrity_failure", "Disclosure must retain its exact canonical Bundle source")
    package = package_value(parse_json(context.read(package_ref).decode("utf-8")))
    if {key: value for key, value in bundle["package"].items() if key != "evidence"} != {
        key: value for key, value in package.items() if key != "evidence"
    } or [item["id"] for item in bundle["package"]["evidence"]] != [
        item["id"] for item in package["evidence"]
    ]:
        raise FairyError("integrity_failure", "Disclosure transport changed its source package fields")
    command = _original_command(record, relations, context)
    before = _before(record, context)
    expected = before.semantic_heads(record["owner"]).get(
        library_slot("d", {"offer_ref": record["value"]["offer_ref"]})
    )
    if command["expected_control"] != expected:
        raise FairyError("integrity_failure", "Disclosure does not consume its exact current Offer head")
    if expected is not None:
        prior = _resolve(expected, context)
        verify_library(prior, _relations(prior, context), context)
    if command["decision"] == "allow" and command["privacy"] != "clear":
        raise FairyError("integrity_failure", "Disclosure allow requires an explicit clear privacy value")


def _original_identity(
    record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext
) -> None:
    command = _original_command(record, relations, context)
    if "message_id" not in command:
        return
    birth = _birth(record, context)
    for sibling in birth["records"]:
        if (
            sibling["key"] == record["ref"]["key"]
            or sibling["owner"] != record["owner"]
            or sibling["kind"] not in control_kinds()
        ):
            continue
        other = {**sibling, "ref": {**record["ref"], "key": sibling["key"]}}
        original = _original_command(other, _relations(other, context), context)
        if original.get("message_id") == command["message_id"]:
            raise FairyError(
                "integrity_failure", "One original message cannot create two control occurrences"
            )
    for prior in _before(record, context).records():
        if prior["owner"] != record["owner"] or prior["kind"] not in control_kinds():
            continue
        prior_relations = _relations(prior, context)
        verify_library(prior, prior_relations, context)
        original = _original_command(prior, prior_relations, context)
        if original.get("message_id") == command["message_id"]:
            raise FairyError(
                "integrity_failure", "Original message identity must reuse its sealed occurrence"
            )


def _task_birth(record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext) -> None:
    assets = _targets(relations, "task.created.applied_asset")
    activations = _targets(relations, "task.created.applied_activation")
    agreements = _targets(relations, "task.created.initial_agreement")
    agreement = _resolve(agreements[0], context)
    governance = _targets(_relations(agreement, context), "agreement.governance")
    if not assets and not activations and not governance and record["value"]["initial_policy"] == "require":
        return
    birth = _birth(record, context)
    for scope in ("personal", "team"):
        if not any(
            f["owner"] == Owner("library", scope).value() and f["access"] == "read"
            for f in birth["footprints"]
        ):
            raise FairyError(
                "integrity_failure", "Task selection must capture read-only Library preconditions"
            )
    before = _before(record, context)
    library = LibraryView(before, context.read)
    _verify_selection(library, context)
    policy = library.applied_policy()
    expected_activations = {canonical(source["activation"]) for source in policy["sources"]}
    if {canonical(ref) for ref in activations} != expected_activations:
        raise FairyError("integrity_failure", "Task birth changed its actual local user activation sources")
    if record["value"]["initial_policy"] == "skip" and policy["policy"] != "skip":
        raise FairyError("integrity_failure", "Task skip lacks applicable unopposed local user sources")
    expected_assets = {canonical(source["package"]) for source in policy["sources"]}
    for reference in governance:
        occurrence = _resolve(reference, context)
        ref = occurrence["value"]["package_ref"]
        if not library.selectable(ref) or library.record(ref)["ref"] != reference:
            raise FairyError("integrity_failure", "New governance is not selectable at task birth")
        expected_assets.add(canonical(reference))
    criterion_values = [
        _resolve(ref, context)["value"]
        for ref in _targets(_relations(agreement, context), "agreement.criterion")
    ]
    for reference in assets:
        if canonical(reference) in expected_assets:
            continue
        occurrence = _resolve(reference, context)
        ref = occurrence["value"]["package_ref"]
        inputs = [
            _resolve(item, context)["value"]["ref"] for item in _targets(relations, "task.created.input")
        ]
        required = validation_criteria(ref)
        if (
            ref not in inputs
            or "candidate" not in agreement["value"]["required_roles"]
            or any(item not in criterion_values for item in required)
            or record["value"]["initial_policy"] != "require"
        ):
            raise FairyError(
                "integrity_failure", "An unselected package is only an exact protected validation input"
            )
        expected_assets.add(canonical(reference))
    if {canonical(ref) for ref in assets} != expected_assets:
        raise FairyError("integrity_failure", "Task birth lost an actual applied package source")


def _asset_call(record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext) -> None:
    if record["value"]["capability"] != "asset.read":
        return
    from astrofairy._kernel import TaskView  # noqa: PLC0415 - historical selection admission.

    inputs = [
        ref for ref in _targets(relations, "call.input") if context.resolve(ref)["kind"] == "asset.package"
    ]
    if len(inputs) != 1:
        raise FairyError("integrity_failure", "Asset read must pin its package before invocation")
    before = _before(record, context)
    state = TaskView.from_history(before, record["owner"]["id"], context.read)
    library = LibraryView(before, context.read)
    _verify_selection(library, context)
    ref = record["value"]["parameters"]["ref"]
    if context.resolve(inputs[0])["value"]["package_ref"] != ref or (
        ref not in state.assets and not library.selectable(ref)
    ):
        raise FairyError("integrity_failure", "New asset read selection is not authorized by its exact cut")
    for scope in ("personal", "team"):
        if not any(
            f["owner"] == Owner("library", scope).value() and f["access"] == "read"
            for f in _birth(record, context)["footprints"]
        ):
            raise FairyError(
                "integrity_failure", "Asset read must retain its read-only Library preconditions"
            )


def _import_birth(record: dict[str, Any], context: CodecContext) -> None:
    if record["value"]["origin"] != "imported":
        return
    before = _before(record, context)
    library = LibraryView(before, context.read)
    _verify_selection(library, context)
    package = package_value(parse_json(context.read(record["value"]["package_ref"]).decode("utf-8")))
    versions = [
        p["version"]
        for p in library.packages.values()
        if p["scope"] == package["scope"] and p["name"] == package["name"]
    ]
    if package["version"] != max(versions, default=0) + 1 or package["base"] != library.head(
        package["scope"], package["name"]
    ):
        raise FairyError("integrity_failure", "Imported candidate must use the actual local version and base")
    transport = record["value"]["import_source"]["transport_ref"]
    if transport in library.packages or any(
        r["kind"] == "asset.package"
        and r["owner"] == record["owner"]
        and r["value"].get("import_source", {}).get("transport_ref") == transport
        for r in before.records()
    ):
        raise FairyError(
            "integrity_failure", "Repeated transport cannot create a new candidate or reset quality"
        )


def verify_library(record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext) -> None:
    if context.budget is not None:
        context.budget.charge("read_records_and_relations")
    identity = canonical(record["ref"])
    if identity in context.verified_library:
        return
    if identity in context.verifying_library:
        raise FairyError("integrity_failure", "Library verification cannot depend on itself")
    context.verifying_library.add(identity)
    try:
        if record["kind"] == "task.created":
            _task_birth(record, relations, context)
        elif record["kind"] == "call":
            _asset_call(record, relations, context)
        elif record["kind"] == "asset.package":
            verify_package(record, relations, context.read, context.resolve)
            _import_birth(record, context)
        elif record["kind"] == "asset.validation":
            _validation(record, relations, context)
        elif record["kind"] == "asset.quality":
            _quality(record, relations, context)
        elif record["kind"] == "asset.disclosure":
            _disclosure(record, relations, context)
        elif record["kind"] in {"asset.choice", "asset.activation"}:
            _control(record, relations, context)
        else:
            raise FairyError("integrity_failure", "Library codec kind is not registered")
        if record["kind"] in control_kinds():
            _original_identity(record, relations, context)
        context.verified_library.add(identity)
    finally:
        context.verifying_library.remove(identity)
