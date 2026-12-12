from __future__ import annotations

import time
import uuid
from contextlib import ExitStack
from typing import TYPE_CHECKING, Any, cast

from astrofairy._contracts import canonical, digest, parse_json, text_value
from astrofairy._documents import freeze
from astrofairy._errors import FairyError, _CoreError
from astrofairy._graph import (
    CommitAuthority,
    Owner,
    RecordRef,
    _read_operation,
    library_slot,
    model_identity,
    validate,
)
from astrofairy._graph_batch import GraphBatch
from astrofairy._library_policy import LibraryView, control_command, control_kinds, validation_state
from astrofairy._limits import LIMITS
from astrofairy._package_codec import (
    PACKAGE_FORMAT,
    bundle_value,
    local_references,
    package_value,
    proposal_value,
    share_bundle,
)
from astrofairy._sharing import SharingContext

if TYPE_CHECKING:
    from collections.abc import Callable

    from astrofairy._graph import Commit, GraphHistory
    from astrofairy._sharing import SharingHost
    from astrofairy._store import Store

ASSET_STATES = frozenset({"candidate", "trial", "stable", "retired"})
MAX_SEARCH_RESULTS = LIMITS.search_max_results


class Library:
    def __init__(
        self, store: Store, search: Any | None = None, *, sharing_host: SharingHost | None = None
    ) -> None:
        self.store = store
        self.search_index = search
        self.sharing_host = sharing_host

    def _history(self) -> GraphHistory:
        return self.store.graph(owners=(Owner("library", "personal"), Owner("library", "team")))

    def view(self, history: GraphHistory | None = None) -> LibraryView:
        with _read_operation() as (budget, deadline):
            return LibraryView(
                self._history() if history is None else history,
                lambda ref: self.store.read_blob(ref, budget=budget, deadline=deadline),
            )

    def status(self, ref: str) -> str:
        return self.view().status(ref)

    def head(self, scope: str, name: str) -> str | None:
        return self.view().head(scope, name)

    def get(self, ref: str) -> dict[str, Any]:
        return self.view().get(ref)

    def governance(self, scope: str | None = None, kind: str | None = "constraint") -> list[dict[str, Any]]:
        return self.view().governance(scope, kind)

    @_read_operation()
    def propose(self, value: dict[str, Any]) -> str:
        return self._candidate(proposal_value(value))

    def _candidate(self, normalized: dict[str, Any], bundle: dict[str, Any] | None = None) -> str:
        owner = Owner("library", normalized["scope"])
        citations = local_references(normalized)
        result: dict[str, str] = {}

        def build(history: GraphHistory) -> Commit:
            view = self.view(history)
            if bundle is not None:
                existing = (
                    bundle["ref"]
                    if bundle["ref"] in view.packages
                    else next(
                        (
                            record["value"]["package_ref"]
                            for record in history.records()
                            if record["kind"] == "asset.package"
                            and record["owner"] == owner.value()
                            and record["value"].get("import_source", {}).get("transport_ref") == bundle["ref"]
                        ),
                        None,
                    )
                )
                if existing is not None:
                    result["ref"] = existing
                    # Replay its original package birth, never its later quality transition.
                    occurrence = view.occurrences[existing][0]
                    return history.commits()[occurrence["commit"]]
            versions = [
                item["version"]
                for item in view.packages.values()
                if item["scope"] == normalized["scope"] and item["name"] == normalized["name"]
            ]
            base = view.head(normalized["scope"], normalized["name"])
            package = package_value(
                {
                    **normalized,
                    "format": PACKAGE_FORMAT,
                    "version": max(versions, default=0) + 1,
                    "base": base,
                }
            )
            data = canonical(package)
            ref = self.store.put(data)
            batch = GraphBatch(history, writes=(owner,))
            content = batch.add(owner, "package-content", "content", {"ref": ref, "bytes": len(data)})
            occurrence = batch.add(
                owner,
                "package",
                "asset.package",
                {
                    "package_ref": ref,
                    "origin": "proposed" if bundle is None else "imported",
                    **(
                        {
                            "import_source": {
                                "source_ref": bundle["source_ref"],
                                "transport_ref": bundle["ref"],
                                "bundle_ref": self.store.put(canonical(bundle)),
                            }
                        }
                        if bundle is not None
                        else {}
                    ),
                },
            )
            batch.link(occurrence, "package_content", content)
            if base is not None:
                batch.link(occurrence, "base", view.record(base)["ref"])
            for citation in citations:
                history.record(citation)
                batch.link(occurrence, "cites", citation)
            quality = batch.add(owner, "quality", "asset.quality", {"status": "candidate"})
            batch.link(quality, "package", occurrence)
            batch.select(owner, library_slot("q", {"package_ref": ref}), quality, basis=[occurrence])
            result["ref"] = ref
            return batch.seal()

        try:
            self.store.commit(
                build,
                authority=CommitAuthority(
                    frozenset({"package"}),
                    frozenset(),
                    frozenset({owner}),
                    records=frozenset(RecordRef.parse(ref) for ref in citations),
                ),
            )
        except FairyError as exc:
            if "ref" not in result:
                raise
            details = dict(exc.details or {})
            details.setdefault("committed", False)
            details.update(
                ref=result["ref"],
                operation="propose",
                recovery={
                    "command": "assets inspect " + result["ref"],
                    "inspect_before_retry": True,
                    "repropose": False,
                },
            )
            raise _CoreError(
                exc.code,
                exc.message,
                details=details,
                controls={
                    "ref": result["ref"],
                    "committed": exc.controls.get("committed", False)
                    if isinstance(exc, _CoreError)
                    else False,
                    "recovery": details["recovery"],
                },
            ) from exc
        return result["ref"]

    @_read_operation()
    def adopt(self, ref: str, task: str, status: str = "trial") -> None:
        if status not in {"trial", "stable"}:
            raise FairyError("invalid", "Adoption status must be trial or stable")
        owner = Owner("library", self.get(ref)["scope"])
        task_owner = Owner("task", task)

        def build(history: GraphHistory) -> Commit:
            from astrofairy._capabilities import builtins  # noqa: PLC0415 - current checker identity comes from the registered builtin contract.

            view = self.view(history)
            package = view.get(ref)
            head = view.head(package["scope"], package["name"])
            if head not in {ref, package["base"]}:
                raise FairyError("conflict", "Package base changed; rebase and validate a new candidate")
            selected = [{"owner": task_owner.value(), "head": history.head(task_owner.value())}]
            fixed = history.close(selected, history.budget)
            capabilities = builtins()
            contracts = {
                name: digest(canonical(capabilities[name].definition(name)))
                for name in ("content.check", "snapshot.check")
            }
            state, evidence = validation_state(fixed, self.store.get, task, ref, contracts)
            batch = GraphBatch(history, writes=(owner,), reads=(task_owner,))
            package_record = view.record(ref)["ref"]
            validation = batch.add(
                owner,
                "validation",
                "asset.validation",
                {"validation_cut": {"heads": selected, "proof": fixed.proof()}},
            )
            batch.link(validation, "package", package_record)
            batch.link(validation, "task", state.created)
            for review in sorted({canonical(item): item for item in evidence}.values(), key=canonical):
                batch.link(validation, "evidence", review)
            quality = batch.add(owner, "quality", "asset.quality", {"status": status})
            batch.link(quality, "package", package_record)
            batch.link(quality, "validated_by", validation)
            batch.select(owner, library_slot("q", {"package_ref": ref}), quality, basis=[validation])
            return batch.seal()

        self.store.commit(
            build,
            authority=CommitAuthority(
                frozenset({"adopt", "validation"}), frozenset({task_owner}), frozenset({owner})
            ),
        )

    @_read_operation()
    def retire(self, ref: str) -> None:
        owner = Owner("library", self.get(ref)["scope"])

        def build(history: GraphHistory) -> Commit:
            view = self.view(history)
            batch = GraphBatch(history, writes=(owner,))
            package = view.record(ref)["ref"]
            quality = batch.add(owner, "quality", "asset.quality", {"status": "retired"})
            batch.link(quality, "package", package)
            batch.select(owner, library_slot("q", {"package_ref": ref}), quality, basis=[package])
            return batch.seal()

        self.store.commit(
            build, authority=CommitAuthority(frozenset({"retire"}), frozenset(), frozenset({owner}))
        )

    @_read_operation()
    def control(self, operation: str, value: dict[str, Any]) -> dict[str, Any]:
        command = control_command(operation, value)
        if operation == "assets.disclosure":
            host = getattr(self, "sharing_host", None)
            if host is None:
                raise FairyError("not_ready", "Disclosure requires a trusted host relay")
            return self.disclosure(command, host.original_user, context=host.read_context)
        result: dict[str, Any] = {}
        initial = self.view()
        target = command.get("target", {"package_ref": command.get("package")})
        scope = initial.get(target["package_ref"])["scope"] if "package_ref" in target else target["scope"]
        owner = Owner("library", scope)
        entry_key = command.get("entry_key")

        def build(history: GraphHistory) -> Commit:
            view = self.view(history)
            if "message_id" in command:
                for record in history.records():
                    if record["owner"] != owner.value() or record["kind"] not in control_kinds():
                        continue
                    original = view.source_command(record["ref"])
                    if original.get("message_id") != command["message_id"]:
                        continue
                    if original != command:
                        raise FairyError(
                            "conflict", "Message identity already binds a different original decision"
                        )
                    result.update(
                        record=record["ref"],
                        duplicate=True,
                        original_effective=view.control(target, entry_key) == record["ref"],
                    )
                    return history.commits()[record["ref"]["commit"]]
            if view.control(target, entry_key) != command["expected_control"]:
                raise FairyError("stale", "Library control differs from the exact original precondition")
            if entry_key is not None:
                package = view.get(command["package"])
                entries = package["content"]["entries"] if package["kind"] == "profile" else []
                if not any(
                    e["key"] == entry_key and e["nature"] == "standing_user_instruction" for e in entries
                ):
                    raise FairyError(
                        "invalid", "Activation requires an exact standing user instruction entry"
                    )
                if command["decision"] == "activate" and not view.selectable(command["package"]):
                    raise FairyError("not_ready", "Activation requires a locally selectable adopted package")
            batch = GraphBatch(history, writes=(owner,))
            raw = canonical(command)
            source = batch.add(
                owner, "original-input", "content", {"ref": self.store.put(raw), "bytes": len(raw)}
            )
            if entry_key is None:
                kind = "asset.choice"
                decision = {key: command[key] for key in ("decision", "target", "text")}
                prefix = "c.v" if "package_ref" in target else "c.f"
                selector = target
            else:
                kind = "asset.activation"
                decision = {key: command[key] for key in ("decision", "entry_key", "value", "text")}
                decision["scope"] = "future_tasks"
                prefix, selector = "a", {**target, "entry_key": entry_key}
            record = batch.add(owner, "decision", kind, decision)
            batch.link(record, "based_on", source)
            if "package_ref" in target:
                batch.link(record, "package", view.record(target["package_ref"])["ref"])
            batch.select(owner, library_slot(prefix, selector), record, basis=[source])
            commit = batch.seal()
            result.update(
                record={"store": history.store_id, "commit": commit.digest, "key": "decision"},
                duplicate=False,
                original_effective=True,
            )
            return commit

        self.store.commit(
            build,
            authority=CommitAuthority(
                frozenset({"capture", "choice" if entry_key is None else "activate", "revoke"}),
                frozenset(),
                frozenset({owner}),
            ),
        )
        return result

    def _search_backend(self) -> Any:
        if self.search_index is None:
            from astrofairy._search import SearchIndex  # noqa: PLC0415 - lazy optional retrieval backend.

            self.search_index = SearchIndex(self.store)
        return self.search_index

    def prepare(self) -> dict[str, Any]:
        prepare = getattr(self._search_backend(), "prepare", None)
        if not callable(prepare):
            raise FairyError(
                "search_not_ready", "The configured search backend does not implement explicit preparation"
            )
        return cast("dict[str, Any]", prepare())

    def search_page(
        self,
        query: str,
        limit: int = LIMITS.search_default_limit,
        scope: str | None = None,
        kind: str | None = None,
        cursor: str | None = None,
        *,
        refresh: bool = False,
    ) -> dict[str, Any]:
        if not isinstance(query, str) or type(limit) is not int or not 1 <= limit <= MAX_SEARCH_RESULTS:
            raise FairyError("invalid", "Search requires text and a bounded result limit")
        self.view().governance(scope, kind)
        return cast(
            "dict[str, Any]",
            self._search_backend().page(query, limit, scope, kind, cursor=cursor, refresh=refresh),
        )

    def search(
        self,
        query: str,
        limit: int = LIMITS.search_default_limit,
        scope: str | None = None,
        kind: str | None = None,
        *,
        refresh: bool = False,
    ) -> list[dict[str, Any]]:
        return cast(
            "list[dict[str, Any]]", self.search_page(query, limit, scope, kind, refresh=refresh)["matches"]
        )

    def _offer(self, ref: str) -> dict[str, Any]:
        raw = self.store.get(ref)
        offer = parse_json(raw.decode("utf-8"))
        validate("DisclosureOffer", offer)
        if (
            canonical(offer) != raw
            or offer["store"] != self.store.store_id
            or offer["model"] != model_identity()
        ):
            raise FairyError(
                "integrity_failure", "Sharing Offer differs from its canonical store/model binding"
            )
        return cast("dict[str, Any]", offer)

    def _share_value(
        self, history: GraphHistory, reference: dict[str, Any], context: SharingContext
    ) -> dict[str, Any]:
        if not isinstance(context, SharingContext):
            raise FairyError("permission", "Sharing requires an independently supplied read context")
        context.check(history.store_id)
        occurrence = history.record(reference)
        if occurrence["kind"] != "asset.package":
            raise FairyError("invalid", "Sharing requires an exact package occurrence")
        source = occurrence["value"]["package_ref"]
        return share_bundle(self.view(history).get(source), source, context.evidence)

    @staticmethod
    def _binding(action: str, offer: dict[str, Any], bundle: dict[str, Any]) -> dict[str, Any]:
        return {
            "action": action,
            "store": offer["store"],
            "model": offer["model"],
            "offer": offer,
            "bundle": bundle,
        }

    @_read_operation()
    def prepare_share(
        self, package_ref: dict[str, Any], purpose: str, context: SharingContext
    ) -> dict[str, Any]:
        reference = RecordRef.parse(package_ref).value()
        purpose = text_value(purpose, "sharing purpose")
        history = self._history()
        bundle = self._share_value(history, reference, context)
        offer = {
            "format": 1,
            "store": history.store_id,
            "model": model_identity(),
            "nonce": uuid.uuid4().hex,
            "package": reference,
            "bundle_ref": digest(canonical(bundle)),
            "purpose": purpose,
        }
        validate("DisclosureOffer", offer)
        raw = canonical(offer)
        if len(raw) > LIMITS.blob_bytes:
            raise FairyError("limit", "Sharing Offer exceeds its byte budget")
        with context.admit(self._binding("prepare", offer, bundle)):
            self.store.put(canonical(bundle))
            offer_ref = self.store.put(raw)
            review = freeze(
                self.store.home,
                {
                    "offer_ref": offer_ref,
                    "offer": offer,
                    "bundle": bundle,
                    "permission": (
                        "Only these exact bytes and this purpose; fresh read/privacy and current allow "
                        "required. No human-read or file-success fact."
                    ),
                },
            )
        return {"offer_ref": offer_ref, "review": review, "expected_control": None}

    def _reproduce(
        self, history: GraphHistory, offer: dict[str, Any], context: SharingContext
    ) -> dict[str, Any]:
        bundle = self._share_value(history, offer["package"], context)
        raw = canonical(bundle)
        if digest(raw) != offer["bundle_ref"] or self.store.get(offer["bundle_ref"]) != raw:
            raise FairyError(
                "integrity_failure", "Current complete conversion differs from the frozen Bundle"
            )
        return bundle

    @_read_operation()
    def disclosure(
        self,
        value: dict[str, Any],
        relay: Callable[[str], dict[str, Any]],
        *,
        context: SharingContext | Callable[[dict[str, Any]], SharingContext] | None = None,
    ) -> dict[str, Any]:
        command = control_command("assets.disclosure", value)
        original = control_command("assets.disclosure", relay(command["message_id"]))
        if original != command:
            raise FairyError("permission", "Disclosure differs from the actual original user input")
        offer = self._offer(command["offer_ref"])
        initial = self._history()
        owner = Owner.parse(initial.record(offer["package"])["owner"])
        slot = library_slot("d", {"offer_ref": command["offer_ref"]})
        result: dict[str, Any] = {}

        def build(history: GraphHistory) -> Commit:
            view = self.view(history)
            current = history.semantic_heads(owner.value()).get(slot)
            for prior in history.records():
                if prior["owner"] != owner.value() or prior["kind"] not in control_kinds():
                    continue
                source = view.source_command(prior["ref"])
                if source.get("message_id") == command["message_id"]:
                    if source != command:
                        raise FairyError(
                            "conflict", "Message identity already binds a different original decision"
                        )
                    result.update(
                        record=prior["ref"], duplicate=True, current_effective=current == prior["ref"]
                    )
                    return history.commits()[prior["ref"]["commit"]]
            if current != command["expected_control"]:
                raise FairyError("stale", "Disclosure differs from its exact current control precondition")
            if command["decision"] == "allow":
                if context is None or command["privacy"] != "clear":
                    raise FairyError(
                        "permission", "Allow requires a separate fresh clear read/privacy context"
                    )
                supplied = context if isinstance(context, SharingContext) else context(offer)
                bundle = self._reproduce(history, offer, supplied)
                permissions.enter_context(supplied.admit(self._binding("allow", offer, bundle)))
            batch = GraphBatch(history, writes=(owner,))
            raw = canonical(command)
            source = batch.add(
                owner, "original-input", "content", {"ref": self.store.put(raw), "bytes": len(raw)}
            )
            encoded = canonical(offer)
            content = batch.add(
                owner, "offer", "content", {"ref": self.store.put(encoded), "bytes": len(encoded)}
            )
            decision = batch.add(
                owner,
                "decision",
                "asset.disclosure",
                {key: command[key] for key in ("offer_ref", "decision", "privacy", "text")},
            )
            batch.link(decision, "based_on", source)
            batch.link(decision, "disclosure_offer", content)
            batch.link(decision, "package", offer["package"])
            batch.select(owner, slot, decision, basis=[source, content, offer["package"]])
            commit = batch.seal()
            result.update(
                record=commit.reference("decision").value(), duplicate=False, current_effective=True
            )
            return commit

        admitted: Commit | None = None
        try:
            with ExitStack() as permissions:
                admitted = self.store.commit(
                    build,
                    authority=CommitAuthority(
                        frozenset({"capture", "disclose"}), frozenset(), frozenset({owner})
                    ),
                )
        except Exception as exc:
            if admitted is not None:
                raise _CoreError(
                    "storage_failed",
                    "Disclosure fact exists but host admission could not finish; inspect by original input",
                    details={"committed": True, "record": result["record"], "stage": "post_commit"},
                    controls={"committed": True, "record": result["record"]},
                ) from exc
            raise
        return result

    @_read_operation()
    def recover_disclosure(self, value: dict[str, Any]) -> dict[str, Any]:
        command = control_command("assets.disclosure", value)
        offer = self._offer(command["offer_ref"])
        history = self._history()
        owner = history.record(offer["package"])["owner"]
        view = self.view(history)
        current = history.semantic_heads(owner).get(library_slot("d", {"offer_ref": command["offer_ref"]}))
        for record in history.records():
            if record["owner"] != owner or record["kind"] not in control_kinds():
                continue
            original = view.source_command(record["ref"])
            if original.get("message_id") == command["message_id"]:
                if original != command:
                    raise FairyError(
                        "conflict", "Message identity already binds a different original decision"
                    )
                return {
                    "record": record["ref"],
                    "duplicate": True,
                    "current_effective": current == record["ref"],
                }
        raise FairyError(
            "not_found", "No sealed occurrence matches this original input; no effect was retried"
        )

    @_read_operation()
    def export(self, decision: dict[str, Any], context: SharingContext | None = None) -> bytes:
        if context is None:
            raise FairyError("not_ready", "Export requires a fresh independently authorized sharing context")
        reference = RecordRef.parse(decision).value()
        connection = self.store.connection
        version = connection.execute("PRAGMA data_version").fetchone()[0]
        changes = connection.total_changes
        history = self._history()
        record = history.record(reference)
        if (
            record["kind"] != "asset.disclosure"
            or record["value"]["decision"] != "allow"
            or record["value"]["privacy"] != "clear"
        ):
            raise FairyError("permission", "Export requires an exact clear allow occurrence")
        offer = self._offer(record["value"]["offer_ref"])
        current = history.semantic_heads(record["owner"]).get(
            library_slot("d", {"offer_ref": record["value"]["offer_ref"]})
        )
        if current != reference:
            raise FairyError("permission", "The supplied sharing decision is no longer current")
        bundle = self._reproduce(history, offer, context)
        raw = canonical(bundle)
        # Refuse any write since expensive verification, including unrelated writes.
        # These are SQLite observations, not another persisted permission/epoch.
        with context.admit(self._binding("export", offer, bundle)), _read_operation() as (budget, deadline):
            waiting = connection.execute("PRAGMA busy_timeout").fetchone()[0]
            remaining = min(waiting, max(0, int((deadline - time.monotonic()) * 1000)))
            if remaining == 0:
                raise FairyError("deadline", "Export exhausted its final admission wait budget")
            connection.execute("PRAGMA busy_timeout = " + str(remaining))
            try:
                with self.store.transaction():
                    if (
                        connection.execute("PRAGMA data_version").fetchone()[0] != version
                        or connection.total_changes != changes
                    ):
                        raise FairyError(
                            "stale", "Sharing source changed before final admission; inspect current control"
                        )
                    budget.charge("read_records_and_relations", 0)
                    if time.monotonic() >= deadline:
                        raise FairyError("deadline", "Export exceeded its final admission deadline")
            finally:
                connection.execute("PRAGMA busy_timeout = " + str(waiting))
        return raw

    @_read_operation()
    def import_bundle(self, data: bytes) -> str:
        if len(data) > LIMITS.command_json_bytes:
            raise FairyError("limit", "Imported bundle exceeds its byte budget")
        bundle = bundle_value(parse_json(data.decode("utf-8")))
        proposal = {
            key: value for key, value in bundle["package"].items() if key not in {"format", "version", "base"}
        }
        return self._candidate(proposal_value(proposal), bundle)
