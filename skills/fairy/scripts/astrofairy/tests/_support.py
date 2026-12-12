from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any

from astrofairy import Workshop
from astrofairy._capabilities import Capability
from astrofairy._graph import GraphRead


def mock_capability(effect: str, handler: Any, template: Capability | None = None) -> Capability:
    return Capability(
        effect,
        handler,
        description="Controlled fixture capability",
        input_schema=template.input_schema
        if template
        else {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    )


ROOT = next(path for path in Path(__file__).resolve().parents if (path / "governance.toml").is_file())


class LiteralSearch:
    def __init__(self, home: Path) -> None:
        self.home = home

    def page(
        self,
        query: str,
        limit: int = 8,
        scope: str | None = None,
        kind: str | None = None,
        *,
        cursor: str | None = None,
        refresh: bool = False,
    ) -> dict[str, Any]:
        del refresh
        from astrofairy._library_policy import LibraryView  # noqa: PLC0415 - verified native fixture.
        from astrofairy._store import Store  # noqa: PLC0415

        store = Store.read_only(self.home)
        try:
            rows = LibraryView(store.graph(), store.get).governance(scope, kind)
        finally:
            store.close()
        words = query.casefold().split()
        result = []
        for row in rows:
            if scope is not None and row["scope"] != scope:
                continue
            if kind is not None and row["kind"] != kind:
                continue
            tags = row["tags"]
            text = " ".join([row["name"], row["summary"], *tags]).casefold()
            score = sum(word in text for word in words)
            if words and score == 0:
                continue
            result.append(
                {
                    "ref": row["ref"],
                    "name": row["name"],
                    "scope": row["scope"],
                    "kind": row["kind"],
                    "summary": row["summary"],
                    "version": row["version"],
                    "score": score,
                }
            )
        result.sort(key=lambda item: (-item["score"], item["name"], item["scope"]))
        offset = 0
        if cursor is not None:
            from astrofairy._pagination import decode_cursor  # noqa: PLC0415 - test fixture.

            offset = decode_cursor(cursor)["offset"]
        page = result[offset : offset + limit]
        response: dict[str, Any] = {"matches": page, "total": len(result)}
        if offset + len(page) < len(result):
            from astrofairy._pagination import encode_cursor  # noqa: PLC0415 - test fixture.

            response["next_cursor"] = encode_cursor({"offset": offset + len(page)})
        return response

    def search(
        self,
        query: str,
        limit: int = 8,
        scope: str | None = None,
        kind: str | None = None,
        *,
        refresh: bool = False,
    ) -> list[dict[str, Any]]:
        return self.page(query, limit, scope, kind, refresh=refresh)["matches"]


class WorkshopTest(unittest.TestCase):
    def task_ids(self) -> list[str]:
        return sorted(
            {
                item["owner"]["id"]
                for item in self.workshop.store.graph().records()
                if item["kind"] == "task.created"
            }
        )

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name).resolve() / "state"
        self.workshop = Workshop(self.home, search=LiteralSearch(self.home))
        self.addCleanup(self.workshop.store.close)

    @staticmethod
    def remove_directory_redirect(path: Path) -> None:
        if path.is_junction():
            path.rmdir()
        elif path.is_symlink():
            path.unlink()

    def directory_redirect(self, path: Path, target: Path) -> str:
        if os.name == "nt":
            powershell = shutil.which("powershell.exe")
            if powershell is None:
                raise FileNotFoundError("Windows native junction tests require Windows PowerShell")
            command = (
                "New-Item -ItemType Junction -Path $env:ASTROFAIRY_TEST_LINK "
                "-Value $env:ASTROFAIRY_TEST_TARGET -ErrorAction Stop | Out-Null"
            )
            subprocess.run(
                [
                    powershell,
                    "-NoProfile",
                    "-NonInteractive",
                    "-EncodedCommand",
                    base64.b64encode(command.encode("utf-16-le")).decode("ascii"),
                ],
                env={**os.environ, "ASTROFAIRY_TEST_LINK": str(path), "ASTROFAIRY_TEST_TARGET": str(target)},
                capture_output=True,
                check=True,
            )
            self.assertTrue(path.is_junction())
            kind = "junction"
        else:
            path.symlink_to(target, target_is_directory=True)
            self.assertTrue(path.is_symlink())
            kind = "symbolic_link"
        self.addCleanup(self.remove_directory_redirect, path)
        return kind

    def file_symlink(self, path: Path, target: Path) -> None:
        try:
            path.symlink_to(target)
        except OSError as exc:
            if os.name == "nt" and getattr(exc, "winerror", None) == 1314:
                self.skipTest(
                    "Native file symlink privilege unavailable (WinError 1314); junction tests still run"
                )
            raise

    def prepare_task(self, task: str) -> None:
        self.refine(task)
        state = self.workshop.state(task)
        if state.plan is None:
            intents = [{"key": "produce", "intention": "Produce the specified test result"}]
            order = ["produce"]
            dependencies = []
            if state.plan_head is not None:
                with GraphRead.open(self.home, task=task) as reader:
                    previous = reader.resolve(state.plan_head)
                    links = previous["relations"]
                    members = [link["target"] for link in links if link["kind"] == "plan.has_intent"]
                    keys = {
                        json.dumps(ref, sort_keys=True): reader.resolve(ref)["value"]["key"]
                        for ref in members
                    }
                    intents = members
                    order = previous["value"]["order"]
                    dependencies = [
                        {
                            "after": keys[json.dumps(link["source"], sort_keys=True)],
                            "before": keys[json.dumps(link["target"], sort_keys=True)],
                        }
                        for link in links
                        if link["kind"] == "plan.depends_on"
                    ]
            self.workshop.submit(
                task,
                {
                    "op": "plan",
                    "expected_agreement": state.agreement,
                    "base_plan": state.plan_head,
                    "reason": "Explicit synthetic work fixture",
                    "intents": intents,
                    "order": order,
                    "dependencies": dependencies,
                },
            )
        state = self.workshop.state(task)
        if not state.confirmation_satisfied:
            self.workshop.submit(
                task,
                {
                    "op": "answer",
                    "kind": "decision",
                    "message_id": "fixture-confirm-" + str(state.seq),
                    "text": "Synthetic user explicitly approves this exact fixture plan",
                    "decision": {
                        "action": "accept",
                        "scope": "brief",
                        "target": {"agreement": state.agreement, "plan": state.plan["ref"]},
                        "expected_confirmation_epoch": state.confirmation_epoch,
                    },
                },
            )

    def produce(
        self,
        task: str,
        text: str = "A useful result",
        *,
        publish: bool = True,
        path: str = "result.md",
        role: str = "main",
    ) -> dict[str, Any]:
        self.prepare_task(task)
        request = self.workshop.submit(
            task,
            {
                "op": "request",
                "purpose": "Produce useful content",
                "expected_context": self.workshop.state(task).context,
            },
        )
        output = self.workshop.submit(
            task, {"op": "report", "call": request["call"], "text": text, "path": path}
        )["outputs"][0]
        if publish:
            self.publish(task, [output], roles=[role])
        return output

    def publish(
        self, task: str, outputs: list[dict[str, Any]], roles: list[str] | None = None
    ) -> dict[str, Any]:
        members = []
        for index, output in enumerate(outputs):
            members.append(
                {
                    "ref": output["ref"],
                    "path": output["path"],
                    "bytes": output["bytes"],
                    "media_type": output["media_type"],
                    "role": roles[index] if roles is not None else "main",
                }
            )
        return self.workshop.submit(
            task, {"op": "publish", "members": members, "expected_context": self.workshop.state(task).context}
        )

    def refine(self, task: str) -> None:
        packet = self.workshop.next(task)
        if packet["provisional"]:
            self.workshop.submit(
                task,
                {
                    "op": "revise",
                    "expected_agreement": packet["agreement"],
                    "goal": packet["goal"],
                    "criteria": packet["criteria"],
                    "reason": "Refine the provisional agreement for the actual task",
                },
            )

    def semantic(self, task: str, criterion: str = "goal", verdict: str = "pass", **extra: Any) -> None:
        self.workshop.submit(
            task,
            {
                "op": "review",
                "expected_context": self.workshop.state(task).context,
                "criterion": criterion,
                "verdict": verdict,
                "basis": "Compared the actual content with the stated criterion",
                **extra,
            },
        )

    def finish(self, task: str, criterion: str = "goal") -> dict[str, Any]:
        self.refine(task)
        self.workshop.submit(task, {"op": "check", "expected_context": self.workshop.state(task).context})
        self.semantic(task, criterion)
        response = self.workshop.submit(
            task,
            {"op": "close", "outcome": "complete", "expected_context": self.workshop.state(task).context},
        )
        delivery = response.get("delivery")
        if not isinstance(delivery, dict) or delivery.get("state") != "validated":
            raise AssertionError(f"close did not validate its delivery: {response}")
        return delivery

    def proposal(self, content: str = "Use concrete evidence and state applicability") -> dict[str, Any]:
        return {
            "name": "evidence-guide",
            "scope": "personal",
            "kind": "guide",
            "summary": "Evidence-based summaries",
            "tags": ["summary", "evidence"],
            "content": content,
            "evidence": [
                {
                    "id": "fixture-evidence",
                    "type": "external",
                    "source": "task:example",
                    "note": "Reviewer found claims easier to inspect",
                }
            ],
        }
