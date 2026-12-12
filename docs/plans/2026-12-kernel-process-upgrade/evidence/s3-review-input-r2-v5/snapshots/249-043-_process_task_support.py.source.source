from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from astrofairy._contracts import task_spec_value
from astrofairy._kernel import TaskView
from astrofairy._store import Store
from astrofairy._task_commands import TaskCommands


class ProcessTaskCase(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name) / "home"
        self.store = Store(self.home)
        self.addCleanup(self.store.close)
        self.commands = TaskCommands(self.store)
        self.task = self.commands.start(
            task_spec_value(
                "Preserve exact task facts",
                {
                    "criteria": [
                        {"id": "faithful", "description": "Preserve original facts", "origin": "user"}
                    ]
                },
            ),
            [],
        )

    def view(self) -> TaskView:
        return TaskView.from_history(self.store.graph(), self.task, self.store.get)

    def send(self, command: dict[str, Any]) -> dict[str, Any]:
        return self.commands.apply(self.task, command)

    def plan(self) -> dict[str, Any]:
        view = self.view()
        return self.send(
            {
                "op": "plan",
                "expected_agreement": view.agreement,
                "base_plan": None,
                "reason": "Inspect two independent sources before delivery",
                "intents": [{"key": key, "intention": "Perform " + key} for key in ("a", "b", "c")],
                "order": ["a", "b", "c"],
                "dependencies": [{"after": "c", "before": key} for key in ("a", "b")],
            }
        )

    def decision(self, *, message: str, action: str = "accept", scope: str = "brief") -> dict[str, Any]:
        view = self.view()
        target = {"agreement": view.agreement, "plan": None if view.plan is None else view.plan["ref"]}
        if scope == "task":
            target["task"] = view.created
        return {
            "op": "answer",
            "kind": "decision",
            "message_id": message,
            "text": "Explicit user control: " + action,
            "decision": {
                "action": action,
                "scope": scope,
                "target": target,
                "expected_confirmation_epoch": view.confirmation_epoch,
            },
        }
