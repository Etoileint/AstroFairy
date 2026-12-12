from __future__ import annotations

from copy import deepcopy

from astrofairy._contracts import canonical
from astrofairy._errors import FairyError
from astrofairy._graph import CommitAuthority, GraphHistory, GraphRead
from astrofairy._task_graph import TaskBatch
from astrofairy._task_input import input_value
from astrofairy.tests._process_task_support import ProcessTaskCase


class ProcessCodecTests(ProcessTaskCase):
    def forged(self) -> TaskBatch:
        command = {"op": "answer", "kind": "context", "message_id": "original", "text": "Original words"}
        batch = TaskBatch(self.store.graph(), self.task)
        value = input_value(command, self.store.put(canonical(command)))
        value["text"] = "Different advertised words"
        batch.add("forged", "input", value)
        return batch

    def test_domain_commit_rejects_a_valid_blob_with_mismatched_input_fields(self) -> None:
        batch = self.forged()
        before = self.view().seq
        authority = CommitAuthority(
            frozenset({"answer.context"}), frozenset(), frozenset({batch.facts.owner})
        )
        with self.assertRaises(FairyError) as caught:
            self.store.commit(lambda _history: batch.seal(), authority=authority)
        self.assertEqual(caught.exception.code, "integrity_failure")
        self.assertEqual(self.view().seq, before)

    def test_local_history_and_full_root_verification_use_the_same_input_codec(self) -> None:
        batch = self.forged()
        commit = batch.seal()
        catalog = self.store.graph().commits()
        catalog[commit.digest] = commit
        self.store.connection.execute(
            "INSERT INTO graph_commits VALUES (?, ?)", (commit.digest, commit.payload_bytes)
        )
        rows = self.store._locator_rows(catalog)
        statements = {
            "graph_owner_entries": (
                "DELETE FROM graph_owner_entries",
                "INSERT INTO graph_owner_entries VALUES (?, ?, ?)",
            ),
            "graph_records": ("DELETE FROM graph_records", "INSERT INTO graph_records VALUES (?, ?, ?, ?)"),
            "graph_relations": (
                "DELETE FROM graph_relations",
                "INSERT INTO graph_relations VALUES (?, ?, ?, ?, ?, ?)",
            ),
            "graph_heads": ("DELETE FROM graph_heads", "INSERT INTO graph_heads VALUES (?, ?, ?)"),
        }
        for table, values in rows.items():
            delete, insert = statements[table]
            self.store.connection.execute(delete)
            self.store.connection.executemany(insert, values)
        with self.assertRaises(FairyError):
            self.store.verify_roots(GraphHistory(self.store.store_id, catalog))
        with GraphRead.open(self.home, task=self.task) as reader:
            for read in (lambda: reader.resolve(commit.reference("forged")), reader.task_view):
                with self.subTest(read=read), self.assertRaises(FairyError) as caught:
                    read()
                self.assertEqual(caught.exception.code, "integrity_failure")

    def test_input_roles_are_not_inferred_from_free_text(self) -> None:
        raw = {
            "op": "answer",
            "kind": "context",
            "message_id": "plain",
            "text": canonical(self.view().agreement).decode(),
        }
        saved = self.send(deepcopy(raw))
        with GraphRead.open(self.home, task=self.task) as reader:
            record = reader.resolve(saved["record"])
        self.assertEqual(record["relations"], [])
