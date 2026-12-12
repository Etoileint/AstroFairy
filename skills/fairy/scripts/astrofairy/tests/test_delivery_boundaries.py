from __future__ import annotations

import ntpath
import shutil
from pathlib import Path
from typing import Any
from unittest.mock import patch

from astrofairy import FairyError, _delivery
from astrofairy._contracts import canonical
from astrofairy._delivery import _manifest_identity
from astrofairy.tests._support import WorkshopTest


class DeliveryBoundaryTests(WorkshopTest):
    def ready_task(self) -> str:
        task = self.workshop.start("Deliver a boundary-checked result")
        self.prepare_task(task)
        self.produce(task)
        self.refine(task)
        self.workshop.submit(task, {"op": "check", "expected_context": self.workshop.state(task).context})
        self.semantic(task)
        return task

    def closed_task(self) -> tuple[str, Path]:
        task = self.ready_task()
        response = self.workshop.submit(
            task,
            {"op": "close", "outcome": "complete", "expected_context": self.workshop.state(task).context},
        )
        delivery = response["delivery"]
        self.assertEqual(delivery["state"], "validated")
        return task, Path(delivery["bag_path"])

    def test_windows_manifest_representation_is_converted_before_classification(self) -> None:
        task, final = self.closed_task()
        bag_type = _delivery._bagit()

        class WindowsBag(bag_type):  # type: ignore[misc, valid-type]
            def __init__(self, path: str) -> None:
                super().__init__(path)
                self.entries = {ntpath.normpath(key): value for key, value in self.entries.items()}

            def validate(self) -> bool:
                return bool(bag_type(self.path).validate())

            def payload_entries(self) -> dict[str, Any]:
                return {key: value for key, value in self.entries.items() if key.startswith("data\\")}

        state = self.workshop.state(task)
        inspection = self.workshop._presentation.inspect(state)
        with patch("astrofairy._delivery._bagit", return_value=WindowsBag):
            _delivery._verify(final, state, self.workshop.store, inspection)

    def test_converted_keys_must_not_collide(self) -> None:
        task, final = self.closed_task()

        class CollidingBag:
            def __init__(self, _path: str) -> None:
                self.entries = {"data\\a.txt": {}, "data/a.txt": {}}

            def validate(self) -> bool:
                return True

            def payload_entries(self) -> dict[str, Any]:
                return dict(self.entries)

            def tagmanifest_files(self) -> list[str]:
                return []

        state = self.workshop.state(task)
        inspection = self.workshop._presentation.inspect(state)
        with (
            patch("astrofairy._delivery._bagit", return_value=CollidingBag),
            self.assertRaisesRegex(FairyError, "collide"),
        ):
            _delivery._verify(final, state, self.workshop.store, inspection)

    def test_manifest_identities_reject_escapes_and_foreign_absolute_paths(self) -> None:
        root = Path(self.temporary.name) / "bag"
        self.assertEqual(_manifest_identity("data\\sub\\file.txt", root), "data/sub/file.txt")
        self.assertEqual(_manifest_identity("data//sub/file.txt", root), "data/sub/file.txt")
        for raw in ("..\\evil.txt", "C:\\outside.txt", "\\\\server\\share\\file.txt", "/etc/passwd"):
            with self.subTest(raw=raw), self.assertRaises(FairyError) as caught:
                _manifest_identity(raw, root)
            self.assertEqual(caught.exception.code, "integrity")

    def test_native_redirects_at_every_delivery_boundary_refuse_ordinary_and_repair(self) -> None:
        for position in ("ancestor", "task", "sequence", "payload"):
            with self.subTest(position=position):
                task, bag = self.closed_task()
                outside = self.home.parent / ("outside-" + position)
                outside.mkdir()
                self.assertFalse(outside.is_relative_to(self.home))
                sentinel = outside / "sentinel.txt"
                sentinel.write_bytes(b"Keep this external target unchanged")
                before = canonical(self.workshop.state(task).history())
                link = {
                    "ancestor": self.home / "deliveries",
                    "task": bag.parent,
                    "sequence": bag,
                    "payload": bag / "data" / "linked",
                }[position]
                saved = self.home.parent / ("saved-" + position)
                exists = link.exists()
                if exists:
                    link.rename(saved)
                try:
                    self.directory_redirect(link, outside)
                    for repair in (False, True):
                        with self.subTest(repair=repair), self.assertRaises(FairyError) as caught:
                            self.workshop.deliver(task, repair=repair)
                        self.assertEqual(caught.exception.code, "unsafe_delivery")
                        self.assertEqual(sentinel.read_bytes(), b"Keep this external target unchanged")
                        self.assertEqual([p.name for p in outside.iterdir()], ["sentinel.txt"])
                        self.assertEqual(canonical(self.workshop.state(task).history()), before)
                    expected = "verify_delivery" if position == "payload" else "inspect_delivery"
                    self.assertEqual(self.workshop.next(task)["action"], expected)
                finally:
                    self.remove_directory_redirect(link)
                    if exists:
                        saved.rename(link)

    def test_ancestor_redirect_is_refused_without_touching_the_target(self) -> None:
        task = self.ready_task()
        external = Path(self.temporary.name) / "outside"
        external.mkdir()
        self.directory_redirect(self.home / "deliveries", external)
        response = self.workshop.submit(
            task,
            {"op": "close", "outcome": "complete", "expected_context": self.workshop.state(task).context},
        )
        delivery = response["delivery"]
        self.assertEqual(delivery["state"], "failed")
        self.assertTrue(delivery["committed"])
        self.assertEqual(delivery["error"]["error"], "unsafe_delivery")
        self.assertEqual(list(external.iterdir()), [])
        self.assertEqual(self.workshop.state(task).outcome, "complete")
        self.assertEqual(self.workshop.next(task)["action"], "inspect_delivery")

    def test_task_root_redirect_is_refused(self) -> None:
        task = self.ready_task()
        external = Path(self.temporary.name) / "outside"
        external.mkdir()
        (self.home / "deliveries").mkdir()
        self.directory_redirect(self.home / "deliveries" / task, external)
        response = self.workshop.submit(
            task,
            {"op": "close", "outcome": "complete", "expected_context": self.workshop.state(task).context},
        )
        self.assertEqual(response["delivery"]["state"], "failed")
        self.assertEqual(list(external.iterdir()), [])
        self.assertEqual(self.workshop.next(task)["action"], "inspect_delivery")

    def test_target_redirect_and_linked_payload_are_refused(self) -> None:
        task, final = self.closed_task()
        external = Path(self.temporary.name) / "outside"
        external.mkdir()
        shutil.rmtree(final)
        self.directory_redirect(final, external)
        with self.assertRaises(FairyError) as caught:
            self.workshop.deliver(task)
        self.assertEqual(caught.exception.code, "unsafe_delivery")
        self.assertEqual(list(external.iterdir()), [])
        self.remove_directory_redirect(final)
        regenerated = self.workshop.deliver(task)
        bag_path = Path(regenerated["bag_path"])
        self.directory_redirect(bag_path / "data" / "linked", external)
        with self.assertRaises(FairyError) as caught:
            self.workshop.deliver(task)
        self.assertEqual(caught.exception.code, "unsafe_delivery")
        self.assertEqual(list(external.iterdir()), [])
