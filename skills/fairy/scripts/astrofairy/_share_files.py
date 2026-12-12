from __future__ import annotations

import os
import stat
import sys
import time
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, Protocol

from astrofairy._errors import FairyError
from astrofairy._graph import _read_operation
from astrofairy._limits import LIMITS

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path


class _ProtectedIO(Protocol):
    O_DIRECTORY: int
    O_NOFOLLOW: int
    O_NONBLOCK: int
    O_PATH: int

    def geteuid(self) -> int: ...
    def fchmod(self, fd: int, mode: int, /) -> None: ...


def _protected_io() -> _ProtectedIO:
    if (
        sys.platform == "win32"
        or os.name != "posix"
        or not all(
            hasattr(os, name)
            for name in ("O_NOFOLLOW", "O_NONBLOCK", "O_DIRECTORY", "O_PATH", "geteuid", "fchmod")
        )
    ):
        raise FairyError("permission", "This platform cannot establish sharing output protection")
    return os


def _identity(value: os.stat_result) -> tuple[int, int]:
    return value.st_dev, value.st_ino


def _fingerprint(value: os.stat_result) -> tuple[int, ...]:
    return (
        *_identity(value),
        value.st_mode,
        value.st_uid,
        value.st_gid,
        value.st_nlink,
        value.st_size,
        value.st_mtime_ns,
        value.st_ctime_ns,
    )


def _private(value: os.stat_result) -> None:
    native = _protected_io()
    if (
        not stat.S_ISREG(value.st_mode)
        or stat.S_IMODE(value.st_mode) != 0o600
        or value.st_uid != native.geteuid()
        or value.st_nlink != 1
    ):
        raise FairyError("permission", "Sharing output must be an owned private regular file")


@contextmanager
def _parent(path: Path) -> Iterator[int]:
    native = _protected_io()
    if ".." in path.parts or len(os.fsencode(path)) > LIMITS.path_bytes:
        raise FairyError("invalid", "Sharing output path is outside its native path contract")
    absolute = path.absolute()
    descriptor = os.open(absolute.anchor, os.O_RDONLY | native.O_DIRECTORY | native.O_NOFOLLOW)
    try:
        for part in absolute.parent.parts[1:]:
            child = os.open(part, os.O_RDONLY | native.O_DIRECTORY | native.O_NOFOLLOW, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
        status = os.fstat(descriptor)
        if status.st_uid != native.geteuid() or stat.S_IMODE(status.st_mode) & 0o022:
            raise FairyError(
                "permission", "Sharing output requires an owned parent without shared write access"
            )
        yield descriptor
    finally:
        os.close(descriptor)


def _open_existing(parent: int, name: str, before: os.stat_result) -> int:
    # Pin without opening the device/FIFO for I/O even if the name changes after
    # lstat. Only a proven private regular inode is reopened through our own fd.
    native = _protected_io()
    pinned = os.open(name, native.O_PATH | native.O_NOFOLLOW, dir_fd=parent)
    try:
        observed = os.fstat(pinned)
        _private(observed)
        if _fingerprint(before) != _fingerprint(observed):
            raise FairyError("conflict", "Sharing output changed before opening")
        descriptor = os.open("/proc/self/fd/" + str(pinned), os.O_RDONLY | native.O_NONBLOCK)
        try:
            opened = os.fstat(descriptor)
            _private(opened)
            if _fingerprint(opened) != _fingerprint(observed):
                raise FairyError("conflict", "Sharing output handle differs from its pinned inode")
        except BaseException:
            os.close(descriptor)
            raise
        return descriptor
    finally:
        os.close(pinned)


def _verify(descriptor: int, expected: bytes, deadline: float) -> os.stat_result:
    before = os.fstat(descriptor)
    _private(before)
    if before.st_size != len(expected):
        raise FairyError("conflict", "Existing sharing output has a different or partial value")
    os.lseek(descriptor, 0, os.SEEK_SET)
    offset = 0
    while offset < len(expected):
        if time.monotonic() >= deadline:
            raise FairyError("deadline", "Sharing output verification exceeded its deadline")
        chunk = os.read(descriptor, min(LIMITS.stream_chunk_bytes, len(expected) - offset))
        if not chunk or chunk != expected[offset : offset + len(chunk)]:
            raise FairyError("conflict", "Existing sharing output differs from its exact admitted bytes")
        offset += len(chunk)
    after = os.fstat(descriptor)
    _private(after)
    if os.read(descriptor, 1) or _fingerprint(before) != _fingerprint(after):
        raise FairyError("conflict", "Sharing output changed during verification")
    return after


@_read_operation()
def write_bundle(path: Path, data: bytes) -> dict[str, Any]:
    """Called only while the trusted host holds exact current path permission.

    An uncertain write leaves its file for read-only inspection; it never deletes,
    replaces or resumes it. A later call can only verify an existing complete value.
    """
    if len(data) > min(LIMITS.command_json_bytes, LIMITS.blob_bytes):
        raise FairyError("limit", "Sharing file exceeds its whole Bundle budget")
    creating = False
    observed: dict[str, Any] | None = None
    try:
        with _read_operation() as (budget, deadline), _parent(path) as parent:
            budget.charge("read_commit_bytes", len(data))
            created = False
            descriptor: int | None = None
            try:
                try:
                    before = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
                except FileNotFoundError:
                    before = None
                if before is not None:
                    _private(before)  # Classify before open; a FIFO/device cannot block us.
                    descriptor = _open_existing(parent, path.name, before)
                else:
                    native = _protected_io()
                    creating = True
                    descriptor = os.open(
                        path.name,
                        os.O_RDWR | os.O_CREAT | os.O_EXCL | native.O_NOFOLLOW | native.O_NONBLOCK,
                        0o600,
                        dir_fd=parent,
                    )
                    created = True
                    native.fchmod(descriptor, 0o600)
                    _private(os.fstat(descriptor))
                    offset = 0
                    while offset < len(data):
                        if time.monotonic() >= deadline:
                            raise FairyError("deadline", "Sharing file write exceeded its deadline")
                        written = os.write(descriptor, data[offset : offset + LIMITS.stream_chunk_bytes])
                        if written <= 0:
                            raise OSError("Sharing file write made no progress")
                        offset += written
                    os.fsync(descriptor)
                verified = _verify(descriptor, data, deadline)
                named = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
                _private(named)
                if _fingerprint(named) != _fingerprint(verified):
                    raise FairyError("conflict", "Sharing output path changed after opening")
                with _parent(path) as current_parent:
                    if _identity(os.fstat(current_parent)) != _identity(os.fstat(parent)):
                        raise FairyError("conflict", "Sharing output parent changed during the effect")
                if created:
                    os.fsync(parent)
                closing = descriptor
                descriptor = None
                os.close(closing)
                observed = {"path": str(path), "status": "created" if created else "verified-existing"}
            finally:
                if descriptor is not None:
                    os.close(descriptor)
    except (OSError, FairyError) as exc:
        if creating or observed is not None:
            return {
                "path": str(path),
                "status": "unknown",
                "error": exc.code if isinstance(exc, FairyError) else "operation_failed",
                "recovery": (
                    "Inspect the existing file read-only against the exact admitted Bundle; "
                    "do not overwrite, remove or resume it."
                ),
            }
        raise
    if observed is None:
        raise FairyError("view_unavailable", "Sharing operation produced no observed file outcome")
    return observed
