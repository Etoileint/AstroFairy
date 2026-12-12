from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SURFACES: dict[str, list[tuple[str, tuple[str, ...]]]] = {
    "README.md": [
        (r"protocol (\d+), stage packet (\d+), store (\d+)", ("protocol", "packet", "store")),
        (r"Receipt projection (\d+) is generated", ("receipt",)),
    ],
    "README.zh-CN.md": [
        (r"协议 (\d+)、阶段包 (\d+)、存储格式 (\d+)", ("protocol", "packet", "store")),
        (r"回执投影 (\d+) 只由", ("receipt",)),
    ],
    "skills/fairy/references/host.md": [
        (
            r"protocol (\d+), stage packet (\d+), receipt projection (\d+) and store (\d+)",
            ("protocol", "packet", "receipt", "store"),
        ),
        (
            r"\| Protocol / stage packet / receipt projection \| (\d+) / (\d+) / (\d+) \|",
            ("protocol", "packet", "receipt"),
        ),
        (r"\| Store \| (\d+) \|", ("store",)),
    ],
    "docs/guides/architecture.md": [
        (r"store(\d+)/protocol(\d+)/packet(\d+)/receipt(\d+)", ("store", "protocol", "packet", "receipt")),
        (r"receipt projection (\d+), fully validates", ("receipt",)),
    ],
    "docs/guides/operation.md": [
        (
            r"store (\d+), protocol (\d+), stage packet (\d+) and receipt projection (\d+)",
            ("store", "protocol", "packet", "receipt"),
        ),
    ],
}


def _constants(path: Path) -> dict[str, int]:
    return {
        target.id: node.value.value
        for node in ast.parse(path.read_text(encoding="utf-8")).body
        if isinstance(node, ast.Assign)
        and isinstance(node.value, ast.Constant)
        and type(node.value.value) is int
        for target in node.targets
        if isinstance(target, ast.Name)
    }


def check(root: Path) -> list[str]:
    package = root / "skills/fairy/scripts/astrofairy"
    contracts = _constants(package / "_contracts.py")
    expected = {
        "protocol": contracts["PROTOCOL_VERSION"],
        "packet": contracts["STAGE_PACKET_VERSION"],
        "receipt": contracts["RECEIPT_PROJECTION_FORMAT"],
        "store": _constants(package / "_store.py")["STORE_VERSION"],
    }
    errors = []
    for name, declarations in SURFACES.items():
        text = (root / name).read_text(encoding="utf-8")
        for pattern, keys in declarations:
            matches = list(re.finditer(pattern, text))
            if len(matches) != 1 or tuple(map(int, matches[0].groups())) != tuple(
                expected[key] for key in keys
            ):
                errors.append(f"Current interface declaration missing, duplicated or stale: {name}: {keys}")
    return errors


def main() -> int:
    errors = check(ROOT)
    for error in errors:
        print(error)
    if not errors:
        print("Current protocol, packet, receipt and store declarations match their source constants")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
