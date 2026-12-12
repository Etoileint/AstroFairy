from __future__ import annotations

import io
import json
import subprocess
import sys
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from unittest.mock import patch

from astrofairy import Capability, FairyError
from astrofairy._cli import main
from astrofairy._contracts import canonical
from astrofairy._errors import _CoreError
from astrofairy._task_commands import task_record
from astrofairy.tests._support import ROOT, WorkshopTest
from astrofairy.tests.test_delivery_hardening import _CommitProxy

if TYPE_CHECKING:
    from astrofairy._capabilities import Context


class CliTests(WorkshopTest):
    def command(self, *arguments: str, projection_failure: bool = False) -> tuple[int, dict[str, Any]]:
        output = io.BytesIO()
        with (
            patch("astrofairy._cli.Workshop", return_value=nullcontext(self.workshop)),
            patch("astrofairy._cli.sys.stdout", SimpleNamespace(buffer=output)),
        ):
            if projection_failure:
                with patch("astrofairy._cli.encode_response", side_effect=FairyError("integrity", "fixture")):
                    status = main(["--home", str(self.home), *arguments])
            else:
                status = main(["--home", str(self.home), *arguments])
        return status, json.loads(output.getvalue())

    def proposal_file(self) -> str:
        path = self.home / "proposal.json"
        path.write_bytes(canonical(self.proposal()))
        return str(path)

    def fail_child_insert(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        self.workshop.store.connection.execute(
            "CREATE TRIGGER fail_child BEFORE INSERT ON graph_commits "
            'WHEN instr(CAST(NEW.payload AS TEXT), \'"kind":"task.created"\') > 0 '
            "BEGIN SELECT RAISE(ABORT, 'injected child failure'); END"
        )
        return task_record(*args, **kwargs)

    def test_compound_proposal_failure_retains_candidate_and_retries_only_validation(self) -> None:
        ids = self.task_ids()
        try:
            with patch("astrofairy._task_learning.task_record", side_effect=self.fail_child_insert):
                status, result = self.command("assets", "propose", self.proposal_file())
        finally:
            self.workshop.store.connection.execute("DROP TRIGGER IF EXISTS fail_child")
        self.assertEqual((status, result["error"]), (1, "storage_failed"))
        self.assertTrue(result["committed"])
        self.assertTrue(result["partial"])
        self.assertFalse(result["validation"]["committed"])
        self.assertEqual(result["validation"]["state"], "not_committed")
        self.assertEqual(self.task_ids(), ids)
        ref = result["ref"]
        self.assertEqual(self.workshop.library.get(ref)["version"], 1)
        library = self.workshop.store.graph().sealed()
        self.assertEqual(result["recovery"]["command"], "assets validate " + ref)
        status, recovered = self.command(*result["recovery"]["command"].split())
        self.assertEqual(status, 0)
        self.assertEqual(set(self.task_ids()) - set(ids), {recovered["validation_task"]})
        self.assertNotEqual(recovered["validation_task"], result["validation_task"])
        history = self.workshop.store.graph()
        self.assertEqual(sum(record["kind"] == "asset.package" for record in history.records()), 1)
        self.assertTrue(set(library).issubset(history.sealed()))
        self.assertEqual(self.workshop.library.get(ref)["version"], 1)

    def test_compound_proposal_preserves_unknown_child_commit_and_identity(self) -> None:
        real = self.workshop.store.connection

        def lose_ack(*args: Any, **kwargs: Any) -> dict[str, Any]:
            self.workshop.store.connection = _CommitProxy(real, lose_acknowledgment=True)
            return task_record(*args, **kwargs)

        try:
            with patch("astrofairy._task_learning.task_record", side_effect=lose_ack):
                status, result = self.command("assets", "propose", self.proposal_file())
        finally:
            self.workshop.store.connection = real
        self.assertEqual(status, 1)
        self.assertTrue(result["committed"])
        self.assertEqual(result["validation"]["committed"], "unknown")
        self.assertEqual(result["validation"]["state"], "unknown")
        child = result["validation_task"]
        self.assertIn(child, self.task_ids())
        self.assertEqual(self.workshop.state(child).seq, 1)
        self.assertEqual(self.workshop.library.get(result["ref"])["version"], 1)
        self.assertEqual(result["recovery"]["command"], "next " + child)
        self.assertTrue(result["recovery"]["inspect_before_retry"])

    def test_proposal_unknown_first_commit_retains_known_value_identity(self) -> None:
        real = self.workshop.store.connection
        self.workshop.store.connection = _CommitProxy(real, lose_acknowledgment=True)
        try:
            status, result = self.command("assets", "propose", self.proposal_file())
        finally:
            self.workshop.store.connection = real
        packages = [r for r in self.workshop.store.graph().records() if r["kind"] == "asset.package"]
        self.assertEqual(len(packages), 1)
        self.assertEqual((status, result["details"]["committed"]), (1, "unknown"))
        self.assertEqual(self.task_ids(), [])
        self.assertIn("ref", result)
        self.assertEqual(result["ref"], packages[0]["value"]["package_ref"])
        self.assertEqual(result["committed"], "unknown")
        self.assertEqual(result["recovery"]["command"], "assets inspect " + result["ref"])

    def test_compound_proposal_workspace_failure_reports_both_committed_phases(self) -> None:
        mkdir = Path.mkdir

        def fail_workspace(path: Path, *args: Any, **kwargs: Any) -> None:
            if path.parent == self.home / "workspaces":
                raise OSError("controlled child workspace failure")
            mkdir(path, *args, **kwargs)

        with patch.object(Path, "mkdir", autospec=True, side_effect=fail_workspace):
            status, result = self.command("assets", "propose", self.proposal_file())
        self.assertEqual(status, 1)
        self.assertTrue(result["committed"])
        self.assertTrue(result["validation"]["committed"])
        self.assertEqual(result["validation"]["state"], "failed_after_commit")
        child = result["validation_task"]
        self.assertIn(child, self.task_ids())
        self.assertEqual(self.workshop.state(child).seq, 1)
        self.assertFalse((self.home / "workspaces" / child).exists())
        self.assertEqual(result["recovery"]["command"], "next " + child)

    def test_compound_proposal_partial_identity_survives_response_export_failure(self) -> None:
        try:
            with patch("astrofairy._task_learning.task_record", side_effect=self.fail_child_insert):
                status, result = self.command(
                    "assets", "propose", self.proposal_file(), projection_failure=True
                )
        finally:
            self.workshop.store.connection.execute("DROP TRIGGER IF EXISTS fail_child")
        self.assertEqual((status, result["error"]), (1, "projection_failed"))
        self.assertTrue(result["committed"])
        self.assertTrue(result["partial"])
        self.assertFalse(result["validation"]["committed"])
        self.assertEqual(result["recovery"]["command"], "assets validate " + result["ref"])
        self.assertEqual(self.workshop.library.get(result["ref"])["version"], 1)
        self.assertEqual(self.task_ids(), [])

    def test_callback_diagnostics_cannot_supply_candidate_recovery_controls(self) -> None:
        fake = {"validation_task": "c" * 32, "ref": "d" * 64, "committed": True, "partial": True}

        def refuse(*_args: Any) -> None:
            if core_error:
                raise _CoreError(
                    "synthetic_refusal", "Public callback diagnostic", details=fake, controls=fake
                )
            raise FairyError("synthetic_refusal", "Public callback diagnostic", details=fake)

        for preflight, core_error in ((True, False), (False, False), (True, True), (False, True)):
            with self.subTest(preflight=preflight, core_error=core_error):
                task = self.workshop.start("Read synthetic context")
                self.workshop.register(
                    "synthetic.read",
                    Capability(
                        "read",
                        refuse,
                        admission="context",
                        description="Synthetic context read",
                        input_schema={
                            "$schema": "https://json-schema.org/draft/2020-12/schema",
                            "type": "object",
                            "properties": {},
                            "additionalProperties": False,
                        },
                        prepare=refuse if preflight else None,
                    ),
                    replace=True,
                )
                command = self.home / "callback-command.json"
                command.write_bytes(
                    canonical({"op": "invoke", "capability": "synthetic.read", "parameters": {}})
                )
                before = self.workshop.store.graph().proof()
                tasks = self.task_ids()
                status, result = self.command("submit", task, "--file", str(command))
                self.assertEqual(status, 1)
                self.assertEqual(self.task_ids(), tasks)
                for key in ("ref", "validation_task", "partial"):
                    self.assertNotIn(key, result)
                self.assertFalse(result.get("committed") is True)
                if preflight:
                    self.assertEqual(result["details"]["ref"], fake["ref"])
                    self.assertEqual(self.workshop.store.graph().proof(), before)
                else:
                    self.assertEqual(result["result"]["details"], fake)
                    self.assertNotEqual(self.workshop.store.graph().proof(), before)

    def test_core_child_and_start_controls_survive_response_export_failure(self) -> None:
        mkdir = Path.mkdir

        def fail_workspace(path: Path, *args: Any, **kwargs: Any) -> None:
            if path.parent == self.home / "workspaces":
                raise PermissionError("Controlled workspace failure")
            mkdir(path, *args, **kwargs)

        ref = self.workshop.library.propose(self.proposal())
        for operation in ("validate", "learn", "start"):
            for fallback in (False, True):
                with self.subTest(operation=operation, fallback=fallback):
                    source = self.workshop.start("Synthetic source")
                    self.workshop.submit(source, {"op": "close", "outcome": "cancelled"})
                    if operation == "validate":
                        arguments = ("assets", "validate", ref)
                    elif operation == "learn":
                        command = self.home / "learn-command.json"
                        command.write_bytes(canonical({"op": "learn"}))
                        arguments = ("submit", source, "--file", str(command))
                    else:
                        arguments = ("start", "--request", "Synthetic new task")
                    before = set(self.task_ids())
                    with patch.object(Path, "mkdir", autospec=True, side_effect=fail_workspace):
                        status, result = self.command(*arguments, projection_failure=fallback)
                    created = set(self.task_ids()) - before
                    self.assertEqual(len(created), 1)
                    child = created.pop()
                    self.assertEqual(status, 1)
                    self.assertEqual(result["error"], "projection_failed" if fallback else "storage_failed")
                    self.assertTrue(result["committed"])
                    self.assertEqual(self.workshop.state(child).seq, 1)
                    self.assertEqual(result["recovery"]["command"], "next " + child)
                    if operation == "learn":
                        self.assertEqual((result["task"], result["learning_task"]), (source, child))
                    elif operation == "validate":
                        self.assertEqual((result["task"], result["validation_task"]), (child, child))
                    else:
                        self.assertEqual(result["task"], child)

    def test_start_unknown_commit_retains_computed_identity_in_fallback(self) -> None:
        for fallback in (False, True):
            with self.subTest(fallback=fallback):
                before = set(self.task_ids())
                real = self.workshop.store.connection
                self.workshop.store.connection = _CommitProxy(real, lose_acknowledgment=True)
                try:
                    status, result = self.command(
                        "start", "--request", "Synthetic task", projection_failure=fallback
                    )
                finally:
                    self.workshop.store.connection = real
                created = set(self.task_ids()) - before
                self.assertEqual(len(created), 1)
                self.assertEqual(status, 1)
                self.assertEqual(result["committed"], "unknown")
                self.assertEqual(result["task"], created.pop())
                self.assertEqual(result["recovery"]["command"], "inspect " + result["task"] + " --history")
                self.assertFalse((self.home / "workspaces" / result["task"]).exists())

    def test_observation_failure_preserves_committed_call_in_fallback(self) -> None:
        def fail_observation(*_args: Any) -> dict[str, Any]:
            self.workshop.store.connection.execute(
                "CREATE TRIGGER fail_observation BEFORE INSERT ON graph_commits "
                'WHEN instr(CAST(NEW.payload AS TEXT), \'"kind":"observation"\') > 0 '
                "BEGIN SELECT RAISE(ABORT, 'injected observation failure'); END"
            )
            return {"outputs": []}

        self.workshop.register(
            "synthetic.read",
            Capability(
                "read",
                fail_observation,
                admission="context",
                description="Synthetic context read",
                input_schema={
                    "$schema": "https://json-schema.org/draft/2020-12/schema",
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False,
                },
            ),
        )
        for fallback in (False, True):
            with self.subTest(fallback=fallback):
                task = self.workshop.start("Synthetic read")
                command = self.home / "invoke-command.json"
                command.write_bytes(
                    canonical({"op": "invoke", "capability": "synthetic.read", "parameters": {}})
                )
                try:
                    status, result = self.command(
                        "submit", task, "--file", str(command), projection_failure=fallback
                    )
                finally:
                    self.workshop.store.connection.execute("DROP TRIGGER IF EXISTS fail_observation")
                self.assertEqual(status, 1)
                self.assertTrue(result["committed"])
                self.assertEqual(result["task"], task)
                state = self.workshop.state(task)
                self.assertEqual(len(state.calls), 1)
                self.assertEqual(result["call"], next(iter(state.calls.values()))["id"])
                self.assertEqual(result["recovery"]["command"], "inspect " + task + " --history")

    def test_callback_call_reference_is_isolated_from_core_observation(self) -> None:
        seen = []

        def handler(context: Context, _parameters: dict[str, Any]) -> dict[str, Any]:
            assert context.call_id is not None
            seen.append(dict(context.call_id))
            context.call_id["key"] = "mutated-by-callback"
            return {"outputs": []}

        self.workshop.register(
            "synthetic.read",
            Capability(
                "read",
                handler,
                admission="context",
                description="Synthetic read",
                input_schema={
                    "$schema": "https://json-schema.org/draft/2020-12/schema",
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False,
                },
            ),
        )
        task = self.workshop.start("Synthetic read")
        command = self.home / "alias-command.json"
        command.write_bytes(canonical({"op": "invoke", "capability": "synthetic.read", "parameters": {}}))
        status, result = self.command("submit", task, "--file", str(command))
        records = self.workshop.store.graph().records()
        calls = [r for r in records if r["kind"] == "call"]
        self.assertEqual(status, 0)
        self.assertEqual(len(calls), 1)
        self.assertEqual(seen, [calls[0]["ref"]])
        self.assertEqual(result["call"], calls[0]["ref"])
        self.assertEqual(result["status"], "ok")
        self.assertEqual(sum(r["kind"] == "observation" for r in records), 1)

    def test_next_and_inspect_do_not_construct_a_missing_home(self) -> None:
        entries = [
            [sys.executable, "-B", "-m", "astrofairy"],
            [sys.executable, "-B", str(ROOT / "skills/fairy/scripts/fairy.py")],
        ]
        for index, entry in enumerate(entries):
            for operation in ("next", "inspect"):
                home = self.home.parent / f"read-only-{index}-{operation}"
                result = subprocess.run(
                    [*entry, "--home", str(home), operation, "a" * 32],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=30,
                )
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stderr, "")
                self.assertIn("error", json.loads(result.stdout))
                self.assertFalse(home.exists())

    def test_missing_dependencies_are_diagnosed_by_both_entrypoints_without_home_creation(self) -> None:
        module = (
            "import runpy,sys;sys.path.insert(0,sys.argv[1]);"
            "sys.argv=['astrofairy',*sys.argv[2:]];runpy.run_module('astrofairy',run_name='__main__')"
        )
        entries = [
            [sys.executable, "-I", "-B", "-S", str(ROOT / "skills/fairy/scripts/fairy.py")],
            [sys.executable, "-I", "-B", "-S", "-c", module, str(ROOT / "skills/fairy/scripts")],
        ]
        for index, entry in enumerate(entries):
            for operation in ("doctor", "schema", "start"):
                with self.subTest(entry=index, operation=operation):
                    home = self.home / f"missing-{index}-{operation}"
                    arguments = [*entry, "--home", str(home), operation]
                    if operation == "start":
                        arguments.extend(["--request", "Work"])
                    result = subprocess.run(
                        arguments, cwd=ROOT, capture_output=True, text=True, check=False, timeout=30
                    )
                    data = json.loads(result.stdout)
                    self.assertEqual(result.stderr, "")
                    self.assertFalse(home.exists())
                    if operation == "schema":
                        self.assertEqual(result.returncode, 0)
                    elif operation == "doctor":
                        self.assertFalse(data["ready"])
                        self.assertEqual(data["runtime"]["error"], "runtime_setup_required")
                    else:
                        self.assertEqual(data["error"], "runtime_setup_required")

    def test_doctor_rejects_a_file_in_the_data_directory_path(self) -> None:
        blocker = self.home / "not-a-directory"
        blocker.write_text("file", encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-B", "-m", "astrofairy", "--home", str(blocker / "state"), "doctor"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=30,
        )
        self.assertEqual(result.returncode, 1)
        self.assertFalse(json.loads(result.stdout)["ready"])
        self.assertEqual(blocker.read_text(encoding="utf-8"), "file")

    def test_doctor_checks_environment_without_creating_state(self) -> None:
        home = self.home / "not-created"
        result = subprocess.run(
            [sys.executable, "-B", "-m", "astrofairy", "--home", str(home), "doctor"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["ready"])
        self.assertFalse(home.exists())

    def test_failed_invocation_has_nonzero_status_and_keeps_receipt(self) -> None:
        task = self.workshop.start("Capture a file")
        self.prepare_task(task)
        result = self.cli(
            "submit",
            task,
            data={
                "op": "invoke",
                "capability": "file.capture",
                "parameters": {"path": "missing.txt"},
                "expected_context": self.workshop.state(task).context,
            },
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["status"], "error")
        self.assertEqual(next(iter(self.workshop.state(task).calls.values()))["status"], "error")

    def cli(self, *arguments: str, data: dict[str, Any] | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", "-m", "astrofairy", "--home", str(self.home), *arguments],
            cwd=ROOT,
            input=json.dumps(data) if data is not None else None,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=30,
        )

    def test_request_with_shell_syntax_is_plain_data(self) -> None:
        request = "给我整理材料 $(echo never) `echo literal`"
        result = self.cli("start", "--request", request)
        self.assertEqual(result.returncode, 0, result.stderr)
        task = json.loads(result.stdout)["task"]
        self.assertEqual(self.workshop.state(task).spec["request"], request)

    def test_json_submission_errors_have_nonzero_status(self) -> None:
        task = self.workshop.start("Work")
        result = self.cli("submit", task, data={"op": "observe", "actor": "runner"})
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["error"], "invalid")

    def test_schema_is_available_without_creating_home(self) -> None:
        home = self.home / "never-created"
        result = subprocess.run(
            [sys.executable, "-B", "-m", "astrofairy", "--home", str(home), "schema"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0)
        self.assertFalse(home.exists())
        self.assertIn("review", json.loads(result.stdout)["commands"])
