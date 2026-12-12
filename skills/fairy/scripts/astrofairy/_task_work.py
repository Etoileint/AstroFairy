from __future__ import annotations

import sqlite3
from copy import deepcopy
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from astrofairy._capabilities import Context, _object_schema, _result_contract, validate_confirmation
from astrofairy._contracts import (
    MODEL_CAPABILITY,
    SchemaContract,
    canonical,
    criterion_fingerprint,
    digest,
    members_value,
    object_value,
    output_value,
    parse_json,
    relative_path,
    snapshot_value,
    strings,
    text_value,
)
from astrofairy._errors import FairyError, _CoreError
from astrofairy._graph import CommitAuthority, GraphRead, Owner, RecordRef, _read_operation, expand_reference
from astrofairy._kernel import (
    TaskView,
    admit_call,
    admit_review,
    reconciliation_for,
    require_open,
    require_sequence,
)
from astrofairy._limits import LIMITS
from astrofairy._task_commands import require_context
from astrofairy._task_graph import TaskBatch, ref_key

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from astrofairy._capabilities import Capability
    from astrofairy._graph import Commit, GraphHistory
    from astrofairy._store import Store


def _model_contract() -> dict[str, Any]:
    return {
        "name": MODEL_CAPABILITY,
        "effect": "reason",
        "admission": "work",
        "description": "Host model work returned through the trusted report adapter",
        "inputSchema": _object_schema(
            {"purpose": {"type": "string"}, "refs": {"type": "array", "items": {"type": "string"}}},
            ("purpose", "refs"),
        ),
        "outputSchema": _result_contract().schema,
    }


class TaskWork:
    def __init__(self, store: Store, capabilities: Mapping[str, Capability], *, search: Any = None) -> None:
        self.store = store
        self.capabilities = capabilities
        self.search = search

    def view(self, history: GraphHistory, task: str) -> TaskView:
        view = TaskView.from_history(history, task, self.store.get)
        return self.assess(view)

    def read(self, task: str) -> TaskView:
        with GraphRead.open(self.store.home, task=task) as reader:
            return self.assess(reader.task_view())

    def assess(self, view: TaskView) -> TaskView:
        view.checker_contracts = {
            name: digest(canonical(item.definition(name)))
            for name, item in self.capabilities.items()
            if name in {"content.check", "snapshot.check"}
        }
        view.live_checkers = True
        return view

    def commit(
        self,
        task: str,
        writer: str,
        command: dict[str, Any],
        build: Callable[[TaskBatch, TaskView], dict[str, Any]],
        *,
        reads: tuple[Owner, ...] = (),
        records: tuple[RecordRef, ...] = (),
    ) -> dict[str, Any]:
        result: dict[str, Any] = {}
        owner = Owner("task", task)

        def admit(history: GraphHistory) -> Commit:
            view = self.view(history, task)
            require_sequence(view, command.get("expected_seq"))
            batch = TaskBatch(history, task, reads=reads)
            result.update(build(batch, view))
            return batch.seal()

        commit = self.store.commit(
            admit,
            authority=CommitAuthority(
                frozenset({writer, "capture"}), frozenset(reads), frozenset({owner}), frozenset(records)
            ),
        )
        for key in ("call", "record"):
            if key in result:
                result[key] = expand_reference(result[key], self.store.store_id, commit.digest)
        return {
            "task": task,
            "seq": next(
                item["next_seq"] for item in commit.value()["footprints"] if item["owner"] == owner.value()
            ),
            **result,
        }

    @staticmethod
    def _call_links(
        batch: TaskBatch,
        call: dict[str, Any],
        view: TaskView,
        command: dict[str, Any],
        *,
        original: dict[str, Any] | None = None,
    ) -> None:
        context = (
            view.context
            if original is None
            else {
                "agreement": original["agreement"],
                "plan": original["plan"],
                "confirmation_epoch": original["confirmation_epoch"],
            }
        )
        if context is None:
            context = {
                "agreement": view.agreement,
                "plan": None,
                "confirmation_epoch": view.confirmation_epoch,
            }
        for role in ("agreement", "plan", "confirmation_epoch"):
            if context[role] is not None:
                batch.link(call, role, context[role])
        intents = command.get("intent_refs", []) if original is None else original["intent_refs"]
        responses = command.get("responds_to", []) if original is None else original["responds_to"]
        if len(intents) + len(responses) + len(command.get("refs", [])) > LIMITS.call_link_refs:
            raise FairyError("limit", "Combined call declaration references exceed their budget")
        plan = context["plan"]
        members = [] if plan is None else batch.facts.targets(plan, "has_intent")
        for reference in intents:
            if reference not in members:
                raise FairyError("invalid", "Declared intent does not belong to the exact call plan")
            batch.link(call, "declares_intent", reference)
        for reference in responses:
            batch.facts.own(reference)
            batch.link(call, "responds_to", reference)

    def request(self, task: str, command: dict[str, Any]) -> dict[str, Any]:
        def build(batch: TaskBatch, view: TaskView) -> dict[str, Any]:
            require_context(view, command["expected_context"])
            purpose = text_value(command["purpose"], "work purpose")
            refs = strings(command.get("refs", []), "input references")
            parameters = {"purpose": purpose, "refs": refs}
            operation = MODEL_CAPABILITY + ":" + digest(canonical(parameters))
            admit_call(view, "reason", operation)
            reference = batch.add(
                "call",
                "call",
                {
                    "capability": MODEL_CAPABILITY,
                    "contract_ref": self.store.put(canonical(_model_contract())),
                    "parameters": parameters,
                    "purpose": purpose,
                    "refs": refs,
                    "admission": "work",
                    "effect": "reason",
                    "counted": True,
                    "operation": operation,
                    "reconciler": None,
                },
            )
            self._call_links(batch, reference, view, command)
            for value in refs:
                Context(self.store, view).content(value)
                targets = [
                    item
                    for item in batch.facts.records
                    if item["kind"] == "content" and item["value"]["ref"] == value
                ]
                if not targets:
                    target = batch.add(
                        "input-" + str(len(batch.records)),
                        "content",
                        {"ref": value, "bytes": self.store.length(value)},
                    )
                else:
                    target = targets[0]["ref"]
                batch.link(reference, "input", target)
            return {"call": reference, "purpose": purpose, "refs": refs, "return_via": "report"}

        return self.commit(task, "request", command, build)

    def _observation(
        self,
        task: str,
        call_ref: dict[str, Any],
        observation: dict[str, Any],
        *,
        expected_seq: int | None = None,
    ) -> dict[str, Any]:
        def build(batch: TaskBatch, view: TaskView) -> dict[str, Any]:
            call = view.calls.get(ref_key(call_ref))
            if call is None:
                raise FairyError("permission", "Observation requires an exact call in this task")
            if observation["origin"] == "model" and (
                call["capability"] != MODEL_CAPABILITY or call["status"] != "pending"
            ):
                raise FairyError("permission", "Model report requires an unresolved model call")
            if observation["status"] == "ok":
                definition = object_value(parse_json(self.store.get(call["contract_ref"]).decode("utf-8")))
                if "outputSchema" in definition:
                    SchemaContract(definition["outputSchema"]).validate(observation["result"])
                proof = reconciliation_for(view, ref_key(call_ref), observation)
                if proof is not None:
                    target = view.calls[ref_key(call["reconciles"])]
                    declared = object_value(
                        parse_json(self.store.get(target["contract_ref"]).decode("utf-8"))
                    )
                    validate_confirmation(proof, observation["result"], declared)
            value = {key: observation[key] for key in ("status", "origin", "result")}
            reference = batch.add("observation", "observation", value)
            batch.link(reference, "observes", call_ref)
            outputs = []
            Context(self.store, view).check_captures(
                {
                    output["ref"]: self.store.length(output["ref"])
                    for output in observation["result"].get("outputs", [])
                }
            )
            for index, raw in enumerate(observation["result"].get("outputs", [])):
                output = output_value(raw)
                size = self.store.length(output["ref"])
                outputs.append({**output, "bytes": size})
                content = batch.add("content-" + str(index), "content", {"ref": output["ref"], "bytes": size})
                occurrence = batch.add("output-" + str(index), "output", outputs[-1])
                batch.link(occurrence, "content", content)
                batch.link(reference, "has_output", occurrence)
            return {"call": call_ref, "record": reference, **observation, "outputs": outputs}

        return self.commit(
            task,
            "report" if observation["origin"] == "model" else "observation",
            {"expected_seq": expected_seq},
            build,
        )

    def report(self, task: str, command: dict[str, Any]) -> dict[str, Any]:
        # The output is immutable before authority changes; failed admission leaves only an orphan blob.
        data = text_value(command["text"], "model output", LIMITS.blob_bytes).encode("utf-8")
        output = {
            "ref": self.store.put(data),
            "path": relative_path(command.get("path", "result.md")),
            "media_type": command.get("media_type", "text/markdown"),
        }
        return self._observation(
            task,
            command["call"],
            {"status": "ok", "origin": "model", "result": {"outputs": [output]}},
            expected_seq=command.get("expected_seq"),
        )

    def invoke(self, task: str, command: dict[str, Any]) -> dict[str, Any]:
        name = command["capability"]
        capability = self.capabilities.get(name)
        if capability is None:
            raise FairyError("missing", "Capability is not registered")
        parameters = object_value(parse_json(canonical(command["parameters"]).decode("utf-8")))
        capability.validate_input(parameters)
        definition = capability.definition(name)
        encoded = canonical(parameters)
        operation = name + ":" + digest(encoded)
        admitted: dict[str, Any] = {}

        def build(batch: TaskBatch, view: TaskView) -> dict[str, Any]:
            require_open(view)
            admitted["known_seq"] = view.seq
            original = None
            if any((call.get("reconciler") or {}).get("name") == name for call in view.calls.values()):
                target_ref = parameters.get("call")
                target = view.calls.get(ref_key(target_ref)) if isinstance(target_ref, dict) else None
                expected = {"name": name, "contract_ref": digest(canonical(definition))}
                if (
                    set(parameters) != {"call"}
                    or target is None
                    or target["effect"] != "write"
                    or target.get("reconciler") != expected
                    or capability.effect != "read"
                ):
                    raise FairyError(
                        "permission", "Reconciler requires the exact pinned writer reference and contract"
                    )
                provenance = {
                    "expected_context": {
                        "agreement": target["agreement"],
                        "plan": target["plan"],
                        "confirmation_epoch": target["confirmation_epoch"],
                    },
                    "intent_refs": target["intent_refs"],
                    "responds_to": target["responds_to"],
                }
                for field, expected in provenance.items():
                    if field in command and canonical(command[field]) != canonical(expected):
                        raise FairyError("invalid", "Recovery cannot replace the original writer provenance")
                original = deepcopy(target)
            if original is None:
                if capability.admission == "work":
                    require_context(view, command.get("expected_context"))
                elif capability.effect != "read":
                    raise FairyError("invalid_contract", "Context capability must be read-only")
            admit_call(view, capability.effect, operation, counted=capability.counted)
            if capability.prepare is not None:
                try:
                    capability.prepare(Context(self.store, view), parameters)
                except FairyError:
                    raise
                except Exception as exc:
                    raise FairyError(
                        "preflight_failed", "Capability preflight failed before recording a call"
                    ) from exc
                if canonical(parameters) != encoded:
                    raise FairyError("invalid_contract", "Preflight must not modify the frozen parameters")
                view = self.view(batch.facts.history, task)
            reconciler = None
            verifier = None
            if capability.reconciler is not None:
                verifier = self.capabilities.get(capability.reconciler)
                if verifier is None or verifier.effect != "read":
                    raise FairyError(
                        "invalid_contract", "Writer reconciler must be a registered read capability"
                    )
                reconciler = {
                    "name": capability.reconciler,
                    "contract_ref": self.store.put(canonical(verifier.definition(capability.reconciler))),
                }
            reference = batch.add(
                "call",
                "call",
                {
                    "capability": name,
                    "contract_ref": self.store.put(canonical(definition)),
                    "parameters": parameters,
                    "refs": [],
                    "admission": capability.admission,
                    "effect": capability.effect,
                    "counted": capability.counted,
                    "operation": operation,
                    "reconciler": reconciler,
                },
            )
            self._call_links(batch, reference, view, command, original=original)
            if name == "asset.read":
                from astrofairy._library_policy import LibraryView  # noqa: PLC0415 - select and pin before invocation.

                library = LibraryView(batch.facts.history, self.store.get)
                selected = parameters["ref"]
                if selected not in view.assets and not library.selectable(selected):
                    raise FairyError("not_ready", "New asset selection requires selectable adopted quality")
                batch.link(reference, "input", library.record(selected)["ref"])
                view = replace(view, assets=sorted({*view.assets, selected}))
            if original is not None:
                batch.link(reference, "reconciles", original["id"])
            candidate = batch.seal()
            admitted["candidate_call"] = candidate.reference("call").value()
            if verifier is not None:
                verifier.validate_input({"call": candidate.reference("call").value()})
                if batch.seal().digest != candidate.digest:
                    raise FairyError(
                        "invalid_contract", "Reconciler input validation modified the writer batch"
                    )
            admitted.update(view=view, recovery=original is not None)
            return {"call": reference}

        try:
            begun = self.commit(
                task,
                "invoke",
                command,
                build,
                reads=(Owner("library", "personal"), Owner("library", "team"))
                if name == "asset.read"
                else (),
            )
        except FairyError as exc:
            details = dict(exc.details or {})
            known = admitted.get("known_seq")
            details.update(
                task=task,
                call=admitted.get("candidate_call"),
                operation=operation,
                known_seq=known,
                attempted_seq=None if known is None else known + 1,
                stage="call",
                invoked=False,
                effect_state="not_started",
                recovery={"command": "inspect " + task + " --history", "repeats_effect": False},
            )
            recovery = dict(exc.controls) if isinstance(exc, _CoreError) else {}
            recovery.update(task=task, call=admitted.get("candidate_call"), recovery=details["recovery"])
            raise _CoreError(exc.code, exc.message, details=details, controls=recovery) from exc
        call_ref = begun["call"]
        try:
            result = object_value(
                capability.handler(Context(self.store, admitted["view"], call_ref, self.search), parameters)
            )
            capability.validate_result(result)
            if capability.admission == "context" and not admitted["recovery"] and result["outputs"]:
                raise FairyError("permission", "Context capability cannot produce formal outputs")
            observation = {"status": "ok", "origin": "tool", "result": result}
            for output in result["outputs"]:
                self.store.get(output["ref"])
            current = self.read(task)
            Context(self.store, current).check_captures(
                {output["ref"]: self.store.length(output["ref"]) for output in result["outputs"]}
            )
            proof = reconciliation_for(current, ref_key(call_ref), observation)
            if proof is not None:
                original = current.calls[ref_key(current.calls[ref_key(call_ref)]["reconciles"])]
                frozen = object_value(parse_json(self.store.get(original["contract_ref"]).decode("utf-8")))
                validate_confirmation(proof, result, frozen)
        except Exception as exc:  # noqa: BLE001 - committed calls must retain unknown writes after extension failures.
            observation = {
                "status": "unknown" if capability.effect == "write" else "error",
                "origin": "tool",
                "result": {
                    "outputs": [],
                    **(
                        exc.as_dict()
                        if isinstance(exc, FairyError)
                        else {"error": "tool_failed", "message": "Tool failed after its call was committed"}
                    ),
                },
            }
        try:
            return {**self._observation(task, call_ref, observation), "effect_state": observation["status"]}
        except (FairyError, sqlite3.Error) as exc:
            original_details = dict(exc.details or {}) if isinstance(exc, FairyError) else {}
            certainty = original_details.pop("commit", "unknown")
            original_details.update(
                task=task,
                call=call_ref,
                operation=operation,
                stage="observed",
                committed=True,
                committed_seq=begun["seq"],
                invoked=True,
                effect_state=observation["status"],
                observation_commit=certainty,
                observed="unknown" if certainty == "unknown" else False,
                recovery={"command": "inspect " + task + " --history", "repeats_effect": False},
            )
            raise _CoreError(
                exc.code if isinstance(exc, FairyError) else "storage_failed",
                "The call is committed but its observation could not be recorded; inspect before retrying",
                details=original_details,
                controls={
                    "task": task,
                    "call": call_ref,
                    "committed": True,
                    "committed_seq": begun["seq"],
                    "recovery": original_details["recovery"],
                },
            ) from exc

    def publish(self, task: str, command: dict[str, Any]) -> dict[str, Any]:
        def build(batch: TaskBatch, view: TaskView) -> dict[str, Any]:
            require_context(view, command["expected_context"])
            members = members_value(command["members"])
            available = {
                (item["ref"], item["path"], item["media_type"], item["bytes"]) for item in view.outputs
            }
            available.update(
                (item["ref"], item["path"], item["media_type"], item["bytes"])
                for snapshot in view.snapshots
                for item in snapshot["members"]
            )
            snapshot = snapshot_value(members)
            self.store.put(canonical({"format": 1, "members": snapshot["members"]}))
            reference = batch.add("snapshot", "snapshot", {"format": 1, "ref": snapshot["ref"]})
            for index, member in enumerate(members):
                if (
                    member["ref"],
                    member["path"],
                    member["media_type"],
                    member["bytes"],
                ) not in available or self.store.length(member["ref"]) != member["bytes"]:
                    raise FairyError(
                        "permission", "Published member must be an exact observed output or existing member"
                    )
                target = batch.add("member-" + str(index), "member", member)
                contents = [
                    item
                    for item in batch.facts.records
                    if item["kind"] == "content" and item["value"]["ref"] == member["ref"]
                ]
                if not contents:
                    raise FairyError("integrity_failure", "Published member has no content occurrence")
                batch.link(target, "content", contents[0]["ref"])
                for item in batch.facts.of_kind("output"):
                    if item["value"] == {key: member[key] for key in ("ref", "path", "bytes", "media_type")}:
                        batch.link(target, "produced_by", item["ref"])
                batch.link(reference, "has_member", target)
            batch.select("snapshot", reference, basis=[reference])
            return {"record": reference, "snapshot": snapshot}

        return self.commit(task, "publish", command, build)

    def review(
        self, task: str, command: dict[str, Any], *, producer: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        def build(batch: TaskBatch, view: TaskView) -> dict[str, Any]:
            require_context(view, command["expected_context"])
            criterion = next(
                (item for item in view.spec["criteria"] if item["id"] == command["criterion"]), None
            )
            if criterion is None or view.snapshot is None:
                raise FairyError("not_ready", "Review needs the current criterion and published snapshot")
            targets = view.current_targets(criterion)
            selected = [
                item
                for item in targets
                if command.get("target") is None
                or command["target"]
                == (
                    item.get("ref")
                    if item["scope"] == "content"
                    else item["member"]["path"]
                    if item["scope"] == "member"
                    else item["snapshot"]
                )
            ]
            if len(selected) != 1:
                raise FairyError("invalid", "Review selector must identify exactly one current target")
            target = selected[0]
            checker = (
                {"producer": "model", "capability": None, "contract_ref": None}
                if producer is None
                else producer["checker"]
            )
            value = {
                "verdict": command["verdict"],
                "revision": command.get("revision", view.revision),
                "basis": command["basis"],
                "checker": checker,
                "target_value": target,
                "criterion_fingerprint": criterion_fingerprint(criterion),
                "snapshot": view.snapshot["ref"],
            }
            review = {
                **value,
                "agreement": view.agreement,
                "criterion": criterion["id"],
                "target": target,
                "producer": checker["producer"],
                "checker_capability": checker["capability"],
                "checker_contract": checker["contract_ref"],
                "call": None if producer is None else producer["call"],
                "replaces": command.get("replaces", []),
            }
            admit_review(view, review)
            reference = batch.add("review", "review", value)
            criterion_ref = next(
                ref
                for ref in batch.facts.targets(view.agreement, "criterion")
                if batch.facts.value(ref, "criterion")["id"] == criterion["id"]
            )
            batch.link(reference, "assesses", criterion_ref)
            batch.link(reference, "agreement", view.agreement)
            batch.link(reference, "snapshot", view.snapshot["record"])
            if target["scope"] == "collection":
                target_ref = view.snapshot["record"]
            elif target["scope"] == "member":
                target_ref = next(
                    ref
                    for ref in batch.facts.targets(view.snapshot["record"], "has_member")
                    if batch.facts.value(ref, "member") == target["member"]
                )
            else:
                target_ref = next(
                    item["ref"]
                    for item in batch.facts.of_kind("content")
                    if item["value"]["ref"] == target["ref"]
                )
            batch.link(reference, "target", target_ref)
            if producer is not None:
                batch.link(reference, "producer", producer["call"])
            for previous in command.get("replaces", []):
                batch.link(reference, "replaces", previous)
            for evidence in command.get("evidence", []):
                batch.link(reference, "evidence", reader.resolve(evidence)["ref"])
            return {"record": reference}

        writer = "review" if producer is None else "check"
        if not command.get("evidence"):
            return self.commit(task, writer, command, build)
        with _read_operation(), GraphRead.open(self.store.home, task=task) as reader:
            records = tuple(
                RecordRef.parse(reader.resolve(evidence)["ref"]) for evidence in command.get("evidence", [])
            )
            return self.commit(task, writer, command, build, records=records)

    def check(self, task: str, command: dict[str, Any]) -> dict[str, Any]:
        initial = self.read(task)
        require_sequence(initial, command.get("expected_seq"))
        require_context(initial, command["expected_context"])
        if initial.snapshot is None:
            raise FairyError("not_ready", "Mechanical checking requires a published snapshot")
        criteria = [item for item in initial.spec["criteria"] if item["checker"] != "semantic"]
        if command.get("criterion") is not None:
            criteria = [item for item in criteria if item["id"] == command["criterion"]]
            if not criteria:
                raise FairyError("invalid", "No matching mechanical criterion")
        cursor = initial.seq
        checks = []
        reused = []
        active = initial.active_reviews()
        unresolved = {review["criterion"] for review in initial.unresolved_failures()}
        for criterion in criteria:
            for target in initial.current_targets(criterion):
                existing = [
                    review
                    for review in active
                    if review["criterion"] == criterion["id"]
                    and canonical(review["target"]) == canonical(target)
                    and review["producer"] == "tool:" + criterion["checker"]
                ]
                if criterion["scope"] == "content" and existing and criterion["id"] not in unresolved:
                    reused.extend(existing)
                    continue
                capability = "snapshot.check" if target["scope"] == "collection" else "content.check"
                parameters = {"checker": criterion["checker"], "parameters": criterion["parameters"]}
                if target["scope"] == "collection":
                    parameters.update(snapshot=target["snapshot"], paths=target["paths"])
                    selector = target["snapshot"]
                else:
                    parameters["ref"] = (
                        target["ref"] if target["scope"] == "content" else target["member"]["ref"]
                    )
                    selector = target["ref"] if target["scope"] == "content" else target["member"]["path"]
                observation = self.invoke(
                    task,
                    {
                        "op": "invoke",
                        "capability": capability,
                        "parameters": parameters,
                        "expected_context": command["expected_context"],
                        "expected_seq": cursor,
                    },
                )
                cursor = observation["seq"]
                checks.append(observation)
                if observation["status"] != "ok":
                    continue
                current = self.read(task)
                if current.snapshot is None or current.snapshot["record"] != initial.snapshot["record"]:
                    raise FairyError("stale", "Publication changed during mechanical checking")
                call = current.calls[ref_key(observation["call"])]
                review = self.review(
                    task,
                    {
                        "op": "review",
                        "criterion": criterion["id"],
                        "target": selector,
                        "verdict": observation["result"]["verdict"],
                        "basis": observation["result"]["basis"],
                        "replaces": [
                            item["id"]
                            for item in current.unresolved_failures()
                            if item["criterion"] == criterion["id"]
                        ],
                        "expected_context": command["expected_context"],
                        "expected_seq": cursor,
                    },
                    producer={
                        "call": observation["call"],
                        "checker": {
                            "producer": "tool:" + criterion["checker"],
                            "capability": capability,
                            "contract_ref": call["contract_ref"],
                        },
                    },
                )
                cursor = review["seq"]
        return {"task": task, "seq": cursor, "checks": checks, "reused": reused}
