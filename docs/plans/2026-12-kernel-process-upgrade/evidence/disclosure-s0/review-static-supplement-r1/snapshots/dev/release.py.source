from __future__ import annotations

import argparse
import json
from pathlib import Path

from dev import _release


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Verify immutable release candidates; never merge, tag, upload or publish"
    )
    operations = parser.add_subparsers(dest="operation", required=True)
    building = operations.add_parser("build")
    building.add_argument("--commit", required=True)
    building.add_argument("--out", type=Path, required=True)
    for name in ("verify", "smoke", "install", "downloads", "report"):
        command = operations.add_parser(name)
        command.add_argument("--workspace", type=Path, required=True)
        if name == "smoke":
            command.add_argument("--temp-root", type=Path)
        elif name == "install":
            command.add_argument("--node", type=Path, required=True)
            command.add_argument("--skills-cli", type=Path, required=True)
            command.add_argument("--python", type=Path, required=True)
            command.add_argument(
                "--tag", action="store_true", help="Check actual remote annotated tag and install its URL"
            )
        elif name == "downloads":
            command.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    if args.operation == "build":
        result = _release.build(args.commit, args.out)
    else:
        workspace = _release.workspace_path(args.workspace)
        if args.operation == "verify":
            result, _profile = _release.verify(workspace)
        elif args.operation == "smoke":
            result = _release.smoke(workspace, temp_root=args.temp_root)
        elif args.operation == "install":
            result = _release.install(workspace, args.node, args.skills_cli, args.python, tagged=args.tag)
        elif args.operation == "downloads":
            result = _release.verify_downloads(workspace, args.directory)
        else:
            result = _release.report(workspace)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
