from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from typing import TYPE_CHECKING, Any

from astrofairy import FairyError, GraphRead, SharingContext, SharingHost
from astrofairy._graph import model_identity

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

    from astrofairy._limits import Budget
    from astrofairy._runtime import Workshop


class ControlledSharing:
    """Synthetic privileged host events, not evidence of real people or rights."""

    def __init__(self, workshop: Workshop) -> None:
        self.workshop = workshop
        self.events: dict[str, dict[str, Any]] = {}
        self.tasks: set[str] = set()
        self.privacy = "clear"
        self.valid = True
        self.path_allowed = True
        self.admissions: list[dict[str, Any]] = []
        self.host = SharingHost(self.original, self.context, self.output)

    def original(self, identity: str) -> dict[str, Any]:
        if identity not in self.events:
            raise FairyError("permission", "No actual controlled user event supplies this input")
        return deepcopy(self.events[identity])

    def resolve(self, reference: dict[str, Any]) -> dict[str, Any]:
        for task in self.tasks:
            with GraphRead.open(self.workshop.store.home, task=task) as reader:
                try:
                    return reader.resolve(reference)
                except FairyError as exc:
                    if exc.code != "not_found":
                        raise
        with GraphRead.open_library(self.workshop.store.home) as reader:
            return reader.resolve(reference)

    def read(self, ref: str, budget: Budget, deadline: float) -> bytes:
        return self.workshop.store.read_blob(ref, budget=budget, deadline=deadline)

    @contextmanager
    def admission(self, binding: dict[str, Any]) -> Iterator[str]:
        if not self.valid:
            raise FairyError("permission", "Controlled host admission lease is no longer valid")
        self.admissions.append(deepcopy(binding))
        yield self.privacy

    def context(self, _request: dict[str, Any] | None = None) -> SharingContext:
        return SharingContext(
            self.workshop.store.store_id, model_identity(), self.resolve, self.read, self.admission
        )

    @contextmanager
    def output(self, path: Path, _binding: dict[str, Any]) -> Iterator[None]:
        if not self.path_allowed or not path.absolute().is_relative_to(
            self.workshop.store.home.parent.absolute()
        ):
            raise FairyError("permission", "Controlled host does not authorize this output path")
        yield

    def command(
        self,
        offer: str,
        identity: str = "controlled-user",
        *,
        decision: str = "allow",
        expected: Any = None,
    ) -> dict[str, Any]:
        command = {
            "op": "assets.disclosure",
            "offer_ref": offer,
            "decision": decision,
            "privacy": "clear" if decision == "allow" else "unknown",
            "text": (
                "Share these exact bytes for the reviewed purpose."
                if decision == "allow"
                else "Withdraw sharing."
            ),
            "message_id": identity,
            "expected_control": expected,
        }
        self.events[identity] = deepcopy(command)
        return command


def controlled_export(workshop: Workshop, ref: str) -> bytes:
    host = ControlledSharing(workshop)
    library = workshop.library
    occurrence = library.view().record(ref)["ref"]
    prepared = library.prepare_share(occurrence, "Controlled roundtrip test", host.context())
    command = host.command(prepared["offer_ref"])
    decision = library.disclosure(command, host.original, context=host.context())
    return library.export(decision["record"], host.context())
