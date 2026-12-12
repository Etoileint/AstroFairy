from __future__ import annotations

import ntpath
import os
import sys
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING

from astrofairy._errors import FairyError

if TYPE_CHECKING:
    from pathvalidate import FileNameValidator


@cache
def _windows_syntax_validator(*, reserved: bool = True) -> FileNameValidator:
    try:
        from pathvalidate import FileNameValidator  # noqa: PLC0415 - preserve dependency-free startup diagnostics.
    except Exception as exc:
        raise FairyError("runtime_setup_required", "Prepare the locked path validation dependency") from exc

    class WindowsSyntaxValidator(FileNameValidator):
        @property
        def max_len(self) -> int:
            return sys.maxsize

    return WindowsSyntaxValidator(platform="Windows", check_reserved=reserved)


def windows_logical_path(value: str) -> str:
    if value.startswith("\\\\?\\UNC\\"):
        value = "\\\\" + value[8:]
    elif value.startswith("\\\\?\\"):
        value = value[4:]
        if not ntpath.splitdrive(value)[0].endswith(":"):
            raise ValueError("Unsupported Windows device namespace")
    if value.startswith("\\\\.\\") or "/" in value:
        raise ValueError("Unsupported Windows path representation")
    drive, tail = ntpath.splitdrive(value)
    if not drive or not ntpath.isabs(value) or not tail.startswith("\\"):
        raise ValueError("Windows filesystem paths must be fully qualified")
    if not drive.startswith("\\\\") and (len(drive) != 2 or not drive[0].isascii() or not drive[0].isalpha()):
        raise ValueError("Invalid Windows drive")
    remote = drive[2:].split("\\") if drive.startswith("\\\\") else []
    if remote and (len(remote) != 2 or not all(remote)):
        raise ValueError("UNC paths require both a server and a share")
    components = [(part, False) for part in remote] + [(part, True) for part in tail[1:].split("\\")]
    for component, reserved in components:
        if component:
            if component in {".", ".."} or component.endswith((".", " ")):
                raise ValueError("Ambiguous Windows path component")
            _windows_syntax_validator(reserved=reserved).validate(component)
    if value != ntpath.normpath(value) and value != drive + "\\":
        raise ValueError("Windows filesystem paths must be canonical")
    return value


def windows_native_path(value: str) -> str:
    logical = windows_logical_path(value)
    result = "\\\\?\\UNC\\" + logical[2:] if logical.startswith("\\\\") else "\\\\?\\" + logical
    if len(result.encode("utf-16-le")) // 2 + 1 > 32767:
        raise ValueError("Windows extended path exceeds its UTF16 limit")
    return result


def native_path(path: Path) -> Path:
    if os.name != "nt":
        return path
    try:
        return Path(windows_native_path(str(path.absolute())))
    except ValueError as exc:
        raise FairyError("invalid", "The Windows filesystem path is not canonical or usable") from exc


def public_path(path: Path) -> Path:
    return Path(windows_logical_path(str(path))) if os.name == "nt" else path
