from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ("codex", "claude-code", "cursor", "github-copilot", "gemini-cli")


def run(arguments: list[str], directory: Path, env: dict[str, str], data: Any = None) -> Any:
    result = subprocess.run(
        arguments,
        cwd=directory,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        input=json.dumps(data) if data is not None else None,
        check=True,
        timeout=600,
    )
    return json.loads(result.stdout)


def probe(
    node: Path,
    cli: Path,
    directory: Path,
    agent: str,
    env: dict[str, str],
    *,
    python: Path,
    source: str,
) -> dict[str, Any]:
    directory.mkdir()
    git = shutil.which("git")
    if git is None:
        raise FileNotFoundError("Git is required for isolated project fixtures")
    subprocess.run([git, "init", "--quiet", str(directory)], check=True, env=env)
    installation = run(
        [
            str(node),
            str(cli),
            "add",
            source,
            "--skill",
            "fairy",
            "--agent",
            agent,
            "--copy",
            "--yes",
            "--json",
        ],
        directory,
        env,
    )
    installed = installation[0]["path"] if isinstance(installation, list) else installation["path"]
    launcher = Path(installed) / "scripts/fairy.py"
    if not launcher.is_file():
        raise ValueError(f"Expected one copied launcher for {agent}: {launcher}")
    with tempfile.TemporaryDirectory(prefix="astrofairy-installed-task-") as temporary:
        runtime_directory = Path(temporary)
        home = directory / "state"
        command = [str(python), "-I", "-B", str(launcher), "--home", str(home)]
        doctor = run([*command, "doctor"], runtime_directory, env)
        if not doctor["ready"] or home.exists():
            raise ValueError("Read-only readiness check failed")
        packet = run(
            [*command, "start", "--request", "Create a brief installation result"], runtime_directory, env
        )
        task = packet["task"]

        def submit(data: dict[str, Any]) -> Any:
            return run([*command, "submit", task], runtime_directory, env, data)

        submit(
            {
                "op": "revise",
                "expected_agreement": packet["agreement"],
                "goal": packet["goal"],
                "criteria": packet["criteria"],
                "assumptions": packet["assumptions"],
                "reason": "Refine the provisional agreement for this installation brief",
            }
        )
        packet = run([*command, "next", task], runtime_directory, env)
        submit(
            {
                "op": "plan",
                "expected_agreement": packet["agreement"],
                "base_plan": None,
                "reason": "Create the explicit installation fixture",
                "intents": [{"key": "produce", "intention": "Produce a checked installation brief"}],
                "order": ["produce"],
                "dependencies": [],
            }
        )
        packet = run([*command, "next", task], runtime_directory, env)
        submit(
            {
                **packet["payload"],
                "message_id": "installation-fixture-accept",
                "text": "Controlled fixture approves this exact plan",
            }
        )
        context = run([*command, "next", task], runtime_directory, env)["expected_context"]
        request = submit(
            {"op": "request", "purpose": "Write the installation brief", "expected_context": context}
        )
        content = (
            "The copied skill produced this brief using prepared runtime dependencies "
            "outside its source checkout."
        )
        reported = submit({"op": "report", "call": request["call"], "text": content, "path": "brief.md"})
        report = reported["outputs"][0]
        ref = report["ref"]
        submit(
            {
                "op": "publish",
                "expected_context": context,
                "members": [
                    {
                        "ref": ref,
                        "path": report["path"],
                        "bytes": report["bytes"],
                        "media_type": report["media_type"],
                        "role": "report",
                    }
                ],
            }
        )
        submit({"op": "check", "expected_context": context})
        submit(
            {
                "op": "review",
                "expected_context": context,
                "criterion": "goal",
                "verdict": "pass",
                "basis": (
                    "This scripted fixture requests a brief installation result and publishes that brief."
                ),
                "evidence": [reported["record"]],
            }
        )
        closed = submit({"op": "close", "outcome": "complete", "expected_context": context})
        delivery = closed["delivery"]
        if delivery.get("state") != "validated":
            raise ValueError(f"Close did not validate delivery: {delivery}")
        if Path(delivery["files"]["brief.md"]).read_text(encoding="utf-8") != content:
            raise ValueError("Delivered content does not match the fixture")
        receipt = json.loads(Path(delivery["receipt_path"]).read_text(encoding="utf-8"))
        if {review["producer"] for review in receipt["reviews"]} != {"model", "tool:nonempty"}:
            raise ValueError("Receipt producer attribution is incorrect")
        from bagit import Bag  # noqa: PLC0415 - lazy optional delivery dependency.

        bag = Bag(delivery["bag_path"])
        if not bag.validate():
            raise ValueError("Upstream BagIt validation failed")
        return {
            "agent": agent,
            "installation": installation,
            "launcher": str(launcher),
            "runtime_cwd": str(runtime_directory),
            "doctor": doctor,
            "close": closed,
            "delivery": delivery,
            "bag_validation": {"valid": True, "members": len(list(bag.payload_files()))},
            "isolation": "Python -I; copied runtime with prepared dependencies",
            "scope": "Installer layout and scripted protocol fixture; native agent/model not exercised",
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Exercise the real skills CLI in isolated project fixtures")
    parser.add_argument("--node", type=Path, required=True)
    parser.add_argument("--skills-cli", type=Path, required=True)
    parser.add_argument(
        "--python", type=Path, default=Path(sys.executable), help="Prepared runtime interpreter"
    )
    parser.add_argument("--source", default=str(ROOT), help="Skill source path or fixed Git tag URL")
    parser.add_argument("--out", type=Path, default=ROOT / ".evaluation/installation")
    arguments = parser.parse_args()
    output = arguments.out.resolve()
    if not output.is_relative_to(ROOT) or output == ROOT:
        parser.error("Keep installation fixtures inside an AstroFairy subdirectory")
    output.mkdir(parents=True, exist_ok=True)
    batch = Path(tempfile.mkdtemp(prefix="run-", dir=output))
    temporary = batch / "tmp"
    temporary.mkdir()
    env = {
        **os.environ,
        "DISABLE_TELEMETRY": "1",
        "DO_NOT_TRACK": "1",
        "ORT_DISABLE_TELEMETRY": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "TMPDIR": str(temporary),
        "XDG_CACHE_HOME": str(batch / "cache"),
    }
    results = []
    for agent in AGENTS:
        results.append(
            probe(
                arguments.node.resolve(),
                arguments.skills_cli.resolve(),
                batch / agent,
                agent,
                env,
                python=arguments.python.absolute(),
                source=arguments.source,
            )
        )
        print(f"{agent}: installed copy and isolated task delivery passed", flush=True)
    (output / "results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
