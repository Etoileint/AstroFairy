from __future__ import annotations

import time
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from astrofairy._contracts import digest
from astrofairy._errors import FairyError
from astrofairy._graph import _read_operation, model_identity, validate
from astrofairy._record_codecs import direct_blob_refs

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from contextlib import AbstractContextManager
    from pathlib import Path

    from astrofairy._limits import Budget


@contextmanager
def _lease[T](manager: AbstractContextManager[T]) -> Iterator[T]:
    failure: BaseException | None = None
    with manager as supplied:
        try:
            yield supplied
        except BaseException as exc:
            failure = exc
            raise
    if failure is not None:
        raise failure


@dataclass(frozen=True)
class SharingContext:
    """A privileged host supplies independent readers and a current admission lease.

    The lease assesses the complete binding (including Bundle and purpose), yields
    clear/restricted/unknown, and keeps its authority valid through the admission.
    It is not a claim of atomicity with external reality or of legal ownership.
    """

    store: str
    model: str
    resolve: Callable[[dict[str, Any]], dict[str, Any]]
    read_blob: Callable[[str, Budget, float], bytes]
    admission: Callable[[dict[str, Any]], AbstractContextManager[str]]

    def check(self, store: str) -> None:
        if self.store != store or self.model != model_identity():
            raise FairyError("permission", "Sharing context belongs to a different store or model")

    def evidence(self, reference: dict[str, Any]) -> list[str]:
        self.check(reference["store"])
        record = self.resolve(deepcopy(reference))
        validate("SafeRecord", record)
        if record["ref"] != reference:
            raise FairyError("integrity_failure", "Authorized reader returned a different occurrence")
        roots = direct_blob_refs(record)
        with _read_operation() as (budget, deadline):
            for root in roots:
                raw = self.read_blob(root, budget, deadline)
                if digest(raw) != root:
                    raise FairyError(
                        "integrity_failure", "Authorized evidence content differs from its identity"
                    )
                if time.monotonic() >= deadline:
                    raise FairyError("deadline", "Sharing source read exceeded its deadline")
        return roots

    @contextmanager
    def admit(self, binding: dict[str, Any]) -> Iterator[None]:
        self.check(binding["store"])
        with _read_operation() as (budget, deadline), _lease(self.admission(deepcopy(binding))) as privacy:
            budget.charge("read_records_and_relations", 0)
            if privacy != "clear":
                raise FairyError("permission", "Current contextual disclosure assessment is not clear")
            if time.monotonic() >= deadline:
                raise FairyError("deadline", "Sharing admission exceeded its deadline")
            yield
            if time.monotonic() >= deadline:
                raise FairyError("deadline", "Sharing admission exceeded its deadline")


@dataclass(frozen=True)
class SharingHost:
    """Installed by the embedding application, never selected by model JSON/argv.

    original_user returns the full actual input by its stable relay identity.
    read_context supplies a separately authorized current reader/assessment.
    output_permission holds current permission for the exact path and binding.
    Same-process Python callers are privileged; this is not a Python sandbox.
    """

    original_user: Callable[[str], dict[str, Any]]
    read_context: Callable[[dict[str, Any]], SharingContext]
    output_permission: Callable[[Path, dict[str, Any]], AbstractContextManager[None]]
