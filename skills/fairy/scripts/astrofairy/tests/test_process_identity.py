from __future__ import annotations

import os
import subprocess
import sys

from astrofairy import FairyError, GraphRead
from astrofairy._contracts import parse_json
from astrofairy._presentation import read_document
from astrofairy.tests._support import WorkshopTest
from astrofairy.tests.test_process_package import proposal


class ProcessIdentityTests(WorkshopTest):
    def adopted(self, *, scope: str = "personal") -> str:
        ref = self.workshop.library.propose({**proposal(), "scope": scope})
        validation = self.workshop.validation_task(ref)
        self.prepare_task(validation)
        self.finish(validation, "asset-fitness")
        self.workshop.library.adopt(ref, validation)
        return ref

    def test_identity_distinguishes_current_experience_and_task_pins_without_writes(self) -> None:
        ref = self.adopted()
        task = self.workshop.start("Fixed task")
        self.prepare_task(task)
        self.workshop.invoke(
            task, "asset.read", {"ref": ref}, expected_context=self.workshop.state(task).context
        )
        proof = self.workshop.store.graph().proof()
        identity = self.workshop.identity(task)
        self.assertEqual(identity["task"]["fixed_assets"], [ref])
        self.assertEqual(identity["adopted_experience"][0]["package"]["ref"], ref)
        self.assertEqual(self.workshop.store.graph().proof(), proof)
        self.workshop.library.retire(ref)
        after = self.workshop.identity(task)
        self.assertEqual(after["adopted_experience"], [])
        self.assertEqual(after["task"]["fixed_assets"], [ref])

    def test_library_reader_scope_and_task_reader_do_not_expand_grants(self) -> None:
        personal = self.adopted()
        team = self.adopted(scope="team")
        with GraphRead.open_library(self.home, scope="personal") as reader:
            view = reader.library_view()
            self.assertEqual([p["ref"] for p in view.governance(None, None)], [personal])
            with self.assertRaises(FairyError):
                view.get(team)
        with GraphRead.open_library(self.home) as reader:
            self.assertEqual(
                {p["ref"] for p in reader.library_view().governance(None, None)}, {personal, team}
            )
        task = self.workshop.start("No asset grant")
        with GraphRead.open(self.home, task=task) as reader, self.assertRaises(FairyError):
            reader.library_view()

    def test_management_identity_document_never_enters_task_only_read_scope(self) -> None:
        ref = self.workshop.library.propose({**proposal(), "content": "Public selected guide. " * 2000})
        validation = self.workshop.validation_task(ref)
        self.prepare_task(validation)
        self.finish(validation, "asset-fitness")
        self.workshop.library.adopt(ref, validation)
        task = self.workshop.start("A task without this asset grant")
        completed = subprocess.run(
            [sys.executable, "-B", "-m", "astrofairy", "--home", str(self.home), "identity", "--task", task],
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True,
            check=False,
            timeout=30,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        response = parse_json(completed.stdout.decode("utf-8"))
        self.assertTrue(response["deferred"])
        with self.assertRaises(FairyError):
            read_document(self.home, response["document"], task=task)
        management = read_document(
            self.home, response["document"], pointer="/adopted_experience/0/package/ref"
        )
        self.assertEqual(parse_json(management["text"]), ref)
