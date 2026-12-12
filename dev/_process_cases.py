from __future__ import annotations

from typing import TYPE_CHECKING, Any

from astrofairy import FairyError, GraphRead, Workshop
from astrofairy._capabilities import Capability, Context
from astrofairy._contracts import canonical
from astrofairy._maintenance import audit_state, backup_state, restore_state
from astrofairy._presentation import read_document
from astrofairy._task_graph import ref_key
from astrofairy.tests._share_support import ControlledSharing
from astrofairy.tests._viewer_support import LiveViewer

from dev._process_fixtures import finish, produce, publish, ready

if TYPE_CHECKING:
    from pathlib import Path


def combined(root: Path) -> dict[str, Any]:
    home = root / "combined-home"
    input_file = root / "source.txt"
    input_file.write_bytes(b"Original controlled source\n" * 1024)
    effects = []
    with Workshop(home) as workshop:
        task = workshop.start(
            "Inspect two sources and preserve exact corrected evidence", inputs=[input_file]
        )
        packet = workshop.next(task)
        workshop.submit(
            task,
            {
                "op": "revise",
                "expected_agreement": packet["agreement"],
                "goal": packet["goal"],
                "criteria": packet["criteria"],
                "reason": "Refine the synthetic request",
            },
        )
        workshop.submit(
            task,
            {
                "op": "plan",
                "expected_agreement": workshop.state(task).agreement,
                "base_plan": None,
                "reason": "Inspect a and b independently, then combine in c",
                "intents": [{"key": k, "intention": "Inspect " + k} for k in ("a", "b", "c")],
                "order": ["a", "b", "c"],
                "dependencies": [{"after": "c", "before": k} for k in ("a", "b")],
            },
        )
        ready(workshop, task)
        previous = workshop.state(task)
        if previous.plan is None:
            raise RuntimeError("Initial fixture plan is missing")
        old = {item["key"]: item["ref"] for item in previous.plan["intents"]}
        begun = workshop.submit(
            task,
            {
                "op": "request",
                "purpose": "Capture original work context",
                "expected_context": previous.context,
            },
        )
        with GraphRead.open(home, task=task) as reader:
            old_frame = reader.query({"kind": "issues"})
        workshop.submit(
            task,
            {
                "op": "plan.patch",
                "expected_agreement": previous.agreement,
                "base_plan": previous.plan["ref"],
                "reason": "Only source b requires rework",
                "upsert": [{"key": "b", "intention": "Inspect corrected b", "revises": old["b"]}],
            },
        )
        patched = workshop.state(task)
        if patched.plan is None:
            raise RuntimeError("Patched fixture plan is missing")
        current = {item["key"]: item["ref"] for item in patched.plan["intents"]}
        if current["a"] != old["a"] or current["c"] != old["c"] or current["b"] == old["b"]:
            raise RuntimeError("Local rework did not preserve the unrelated intentions")
        ready(workshop, task)
        late = workshop.submit(
            task,
            {
                "op": "report",
                "call": begun["call"],
                "text": "Original context result",
                "path": "original.txt",
            },
        )["outputs"][0]
        if workshop.state(task).calls[ref_key(begun["call"])]["plan"] != previous.plan["ref"]:
            raise RuntimeError("Late report lost its original call context")
        output = produce(workshop, task, "Corrected combined result", "result.txt")
        publish(workshop, task, [late, output])
        with GraphRead.open(home, task=task) as reader:
            if reader.query({"kind": "issues"}, cut=old_frame["cut"]) != old_frame:
                raise RuntimeError("A later plan changed a fixed historical frame")
        delivery = finish(workshop, task)
        workshop.submit(
            task, {"op": "feedback", "kind": "comment", "text": "Source b needed a targeted correction"}
        )
        learning = workshop.learning_task(task)
        child = workshop.state(learning)
        captured = child.captured_sources[0]
        before = read_document(home, captured["document"], task=learning, pointer="/feedback")
        workshop.submit(task, {"op": "feedback", "text": "A later independent observation"})
        after = read_document(home, captured["document"], task=learning, pointer="/feedback")
        if after["text"] != before["text"]:
            raise RuntimeError("Learning silently acquired later source history")
        ref = workshop.library.propose(
            {
                "name": "targeted-evidence",
                "scope": "personal",
                "kind": "guide",
                "summary": "Preserve unrelated verified sources during local rework",
                "tags": ["evidence"],
                "content": "Rework the named source and keep original context identities.",
                "evidence": [
                    {
                        "id": "captured",
                        "type": "local",
                        "records": [captured["ref"]],
                        "note": "Fixed captured learning source",
                    }
                ],
            }
        )
        validation = workshop.validation_task(ref)
        ready(workshop, validation)
        finish(workshop, validation, "asset-fitness")
        workshop.library.adopt(ref, validation, "stable")
        host = ControlledSharing(workshop)
        host.tasks.update({task, learning, validation})
        offer = workshop.library.prepare_share(
            workshop.library.view().record(ref)["ref"], "Controlled exact-data roundtrip", host.context()
        )
        command = host.command(offer["offer_ref"], "integration-allow")
        decision = workshop.library.disclosure(command, host.original, context=host.context())["record"]
        exported = workshop.library.export(decision, host.context())
        with Workshop(root / "receiver") as receiver:
            imported = receiver.library.import_bundle(exported)
            if receiver.library.status(imported) != "candidate":
                raise RuntimeError("Import incorrectly acquired source quality or activation")
        revoked = host.command(offer["offer_ref"], "integration-revoke", decision="revoke", expected=decision)
        workshop.library.disclosure(revoked, host.original, context=host.context())
        try:
            workshop.library.export(decision, host.context())
        except FairyError as error:
            if error.code != "permission":
                raise
        else:
            raise RuntimeError("Revoked disclosure remained exportable")
        uncertain = workshop.start("Preserve an uncertain local write without retry")
        ready(workshop, uncertain)

        def interrupted(_context: Context, _parameters: dict[str, Any]) -> dict[str, Any]:
            effects.append("write result lost")
            raise OSError("Controlled unknown effect")

        workshop.register(
            "fixture.uncertain",
            Capability(
                "write",
                interrupted,
                description="Owned synthetic write",
                input_schema={
                    "$schema": "https://json-schema.org/draft/2020-12/schema",
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False,
                },
            ),
        )
        invocation = {
            "op": "invoke",
            "capability": "fixture.uncertain",
            "parameters": {},
            "expected_context": workshop.state(uncertain).context,
        }
        if workshop.submit(uncertain, invocation)["status"] != "unknown":
            raise RuntimeError("Uncertain write was fabricated as complete")
        try:
            workshop.submit(uncertain, invocation)
        except FairyError as error:
            if error.code != "unknown":
                raise
        else:
            raise RuntimeError("Unknown write was blindly repeated")
        if len(effects) != 1:
            raise RuntimeError("Unknown effect handler was replayed")
        with LiveViewer(home, task) as viewer:
            frame = viewer.frame()
            with GraphRead.open(home, task=task) as reader:
                if reader.query({"kind": "issues"}, cut=frame["cut"]) != frame:
                    raise RuntimeError("Viewer and source graph disagree at the same cut")
        proof = workshop.store.graph().proof()
        task_seq = workshop.state(task).seq
    audited = audit_state(home)
    backup = backup_state(home, root / "combined-backup")
    restored = restore_state(root / "combined-backup", root / "combined-restored")
    with Workshop(root / "combined-restored") as recovered:
        if recovered.store.graph().proof() != proof or recovered.state(task).seq != task_seq:
            raise RuntimeError("Typed recovery changed original graph identities")
        if recovered.library.status(ref) != "stable" or recovered.state(uncertain).execution_settled():
            raise RuntimeError("Recovery lost asset quality or unresolved effects")
        if canonical(recovered.library.get(ref)) != recovered.store.get(ref):
            raise RuntimeError("Recovery changed canonical package bytes")
    return {
        "status": "passed",
        "task": task,
        "learning": learning,
        "validation": validation,
        "local_rework": {"reused": ["a", "c"], "replaced": ["b"]},
        "historical_cut": old_frame["cut"],
        "delivery": delivery["state"],
        "asset": ref,
        "disclosure": decision,
        "bundle_bytes": len(exported),
        "unknown_task": uncertain,
        "effect_invocations": len(effects),
        "audit": audited,
        "backup": backup,
        "restored": restored,
        "source_and_restored_proof": proof,
        "limits": (
            "Actual SDK, native HTTP and storage; controlled sharing-host and injected owned uncertainty, "
            "no real human/rights/model inference. Search/embedding/native-agent usability are not claimed."
        ),
    }
