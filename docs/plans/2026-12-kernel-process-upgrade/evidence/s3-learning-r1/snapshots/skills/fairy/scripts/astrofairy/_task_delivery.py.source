from __future__ import annotations

from typing import TYPE_CHECKING, Any

from astrofairy._capabilities import Context
from astrofairy._contracts import canonical, delivery_plan_value, snapshot_value
from astrofairy._errors import FairyError
from astrofairy._kernel import require_sequence
from astrofairy._task_commands import require_context

if TYPE_CHECKING:
    from astrofairy._kernel import TaskView
    from astrofairy._task_graph import TaskBatch
    from astrofairy._task_work import TaskWork


class TaskDelivery:
    def __init__(self, work: TaskWork) -> None:
        self.work = work

    def prepare(
        self, task: str, plan: Any, *, expected_context: dict[str, Any], expected_seq: int | None = None
    ) -> dict[str, Any]:
        incoming = delivery_plan_value(plan)
        view = self.work.read(task)
        require_context(view, expected_context)
        require_sequence(view, expected_seq)
        if view.delivery_plan is None:

            def build(batch: TaskBatch, current: TaskView) -> dict[str, Any]:
                require_context(current, expected_context)
                if current.delivery_plan is not None:
                    raise FairyError("conflict", "A delivery plan was recorded concurrently")
                reference = batch.add("delivery-plan", "delivery.plan", {"format": 1, "members": incoming})
                batch.select("delivery_plan", reference, basis=[reference])
                return {"record": reference}

            self.work.commit(task, "prepare-delivery", {"expected_seq": expected_seq}, build)
            view = self.work.read(task)
        if view.delivery_plan is None:
            raise FairyError("integrity_failure", "Delivery plan is missing after its commit")
        recorded = {item["path"]: item for item in view.delivery_plan["members"]}
        if any(recorded.get(item["path"]) != item for item in incoming["members"]):
            raise FairyError("conflict", "The recorded delivery member plan is fixed")
        desired = view.delivery_plan["members"]
        completed = sorted(view.delivery_progress)
        members = []
        reused = []
        for index, item in enumerate(desired):
            view = self.work.read(task)
            require_context(view, expected_context)
            output = view.delivery_progress.get(item["path"])
            path = Context(self.work.store, view).path(item["path"])
            candidates = [
                entry
                for entry in view.outputs
                if entry["path"] == item["path"] and entry["media_type"] == item["media_type"]
            ]
            if output is None and path.is_file():
                ref, _size = self.work.store.hash_file(path)
                output = next((entry for entry in candidates if entry["ref"] == ref), None)
            elif output is None and candidates:
                output = candidates[-1]
            if output is None:
                if not path.is_file():
                    raise FairyError(
                        "missing",
                        "Delivery member file is missing",
                        details={
                            "task": task,
                            "seq": view.seq,
                            "completed": completed,
                            "remaining": [entry["path"] for entry in desired[index:]],
                        },
                    )
                observation = self.work.invoke(
                    task,
                    {
                        "op": "invoke",
                        "capability": "file.capture",
                        "parameters": {"path": item["path"], "media_type": item["media_type"]},
                        "expected_context": expected_context,
                    },
                )
                if observation["status"] != "ok" or not observation["outputs"]:
                    raise FairyError(
                        "capture_failed",
                        "Delivery capture did not produce a known output",
                        details={
                            "task": task,
                            "call": observation["call"],
                            "completed": completed,
                            "remaining": [entry["path"] for entry in desired[index:]],
                        },
                    )
                output = observation["outputs"][0]
            else:
                reused.append(item["path"])
            member = {
                **{key: output[key] for key in ("ref", "path", "bytes", "media_type")},
                "role": item["role"],
            }
            if item["path"] not in view.delivery_progress:
                self._progress(task, member, expected_context)
            if item["path"] not in completed:
                completed.append(item["path"])
            members.append(member)
        snapshot = snapshot_value(members)
        current = self.work.read(task)
        if current.snapshot is not None and canonical(current.snapshot["members"]) == canonical(
            snapshot["members"]
        ):
            published = {"snapshot": current.snapshot, "reused": True}
        else:
            published = self.work.publish(
                task, {"op": "publish", "members": members, "expected_context": expected_context}
            )
        checked = self.work.check(task, {"op": "check", "expected_context": expected_context})
        return {
            "task": task,
            "seq": self.work.read(task).seq,
            "members": members,
            "reused_members": reused,
            "published": published,
            "checks": checked["checks"],
            "reused_checks": checked["reused"],
        }

    def _progress(self, task: str, member: dict[str, Any], expected_context: dict[str, Any]) -> None:
        def build(batch: TaskBatch, view: TaskView) -> dict[str, Any]:
            require_context(view, expected_context)
            if view.delivery_plan is None:
                raise FairyError("not_ready", "Delivery progress requires a fixed member plan")
            reference = batch.add(
                "delivery-progress", "delivery.progress", {"member": member, "status": "done"}
            )
            batch.link(reference, "plan", view.delivery_plan["record"])
            return {"record": reference}

        self.work.commit(task, "prepare-delivery", {}, build)
