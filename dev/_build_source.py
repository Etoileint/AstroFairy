from __future__ import annotations

import shutil
import subprocess
from typing import TYPE_CHECKING

from dev._records import git, relative_name, source_file, tool_environment

if TYPE_CHECKING:
    from pathlib import Path


def copy_source(source: Path, target: Path, *, history: bool = False) -> Path:
    if target.exists() or target.is_symlink():
        raise FileExistsError("Build source must be a new directory")
    names = {
        relative_name(item.decode("utf-8"))
        for item in git("ls-files", "--cached", "--others", "--exclude-standard", "-z", root=source).split(
            b"\0"
        )
        if item
    }
    if history:
        program = shutil.which("git")
        if program is None:
            raise FileNotFoundError("Git is required for isolated history")
        subprocess.run(
            [
                program,
                "clone",
                "--local",
                "--no-hardlinks",
                "--no-checkout",
                "--quiet",
                str(source.absolute()),
                str(target.absolute()),
            ],
            env=tool_environment(),
            check=True,
            capture_output=True,
        )
        if (target / ".git/objects/info/alternates").exists():
            raise ValueError("Build history must not share writable object storage")
    else:
        target.mkdir(parents=True)
    for name in sorted(names):
        path = source / name
        if not path.exists():
            continue
        original = source_file(path, root=source)
        destination = target / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original, destination)
    return target
