from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from astrofairy import Workshop
from astrofairy._presentation import read_document
from astrofairy._search import SearchIndex

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dev._process_fixtures import finish, produce, ready  # noqa: E402 - standalone development entry resolves its own package.


def _complete(
    workshop: Workshop, request: str, text: str, *, role: str = "main", read_asset: str | None = None
) -> tuple[str, dict[str, Any], dict[str, Any] | None]:
    task = workshop.start(request)
    packet = workshop.next(task)
    workshop.submit(
        task,
        {
            "op": "revise",
            "expected_agreement": packet["agreement"],
            "goal": packet["goal"],
            "criteria": packet["criteria"],
            "reason": "Refine the explicit synthetic evaluation task",
            "required_roles": [role],
        },
    )
    ready(workshop, task)
    asset_read = (
        workshop.invoke(
            task, "asset.read", {"ref": read_asset}, expected_context=workshop.state(task).context
        )
        if read_asset is not None
        else None
    )
    output = produce(workshop, task, text, "result.md")
    workshop.submit(
        task,
        {
            "op": "publish",
            "expected_context": workshop.state(task).context,
            "members": [
                {**{key: output[key] for key in ("ref", "path", "bytes", "media_type")}, "role": role}
            ],
        },
    )
    finish(workshop, task)
    return task, output, asset_read


def _validate(workshop: Workshop, package: dict[str, Any]) -> tuple[str, str]:
    ref = workshop.library.propose(package)
    task = workshop.validation_task(ref)
    ready(workshop, task)
    finish(workshop, task, "asset-fitness")
    workshop.library.adopt(ref, task, "stable")
    return ref, task


def _package(name: str, content: str, summary: str, source: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": name,
        "scope": "personal",
        "kind": "guide",
        "summary": summary,
        "tags": ["brief", "evidence"],
        "content": content,
        "evidence": [
            {"id": "observed", "type": "local", "records": [source], "note": "Captured evaluation source"}
        ],
    }


def _run(root: Path) -> dict[str, Any]:
    root.mkdir(parents=True, exist_ok=True)
    model_cache = Path(os.environ.get("ASTROFAIRY_MODEL_CACHE", ".cache/fastembed")).resolve()
    workshop = Workshop(root / "state")
    workshop.library.search_index = SearchIndex(workshop.store, model_cache=model_cache)
    started = time.perf_counter()
    source, _, _ = _complete(
        workshop,
        "Draft a short brief from a source note",
        "State the audience, the decision and the evidence. Keep the brief to one page.",
    )
    workshop.submit(
        source, {"op": "feedback", "kind": "positive", "text": "The one-page structure worked for review"}
    )
    maintenance = workshop.learning_task(source)
    captured = workshop.state(maintenance).captured_sources[0]
    page = read_document(workshop.store.home, captured["document"], task=maintenance, pointer="/feedback/0")
    feedback = json.loads(page["text"])
    package = _package(
        "source-brief-method",
        "Lead with audience and decision, then evidence, then limits. Keep the main brief to one page.",
        "One-page source brief method",
        captured["ref"],
    )
    asset, _validation = _validate(workshop, package)
    formed = time.perf_counter() - started

    started = time.perf_counter()
    first_page = workshop.library.search_page("one page source brief method", limit=8, refresh=True)
    search_seconds = time.perf_counter() - started
    first_names = [item["name"] for item in first_page["matches"]]
    reuse_task, _reuse_output, read = _complete(
        workshop,
        "Use the adopted one-page brief method for a new source note",
        "A new brief",
        read_asset=asset,
    )
    reuse_seconds = time.perf_counter() - started
    reuse_resources = workshop.next(reuse_task)["resources"]

    revision_started = time.perf_counter()
    revised_ref, _revision_validation = _validate(
        workshop,
        _package(
            "source-brief-method",
            (
                "Lead with audience and decision, then evidence, limits and a named owner. "
                "Keep the brief to one page."
            ),
            "One-page source brief method, revised",
            captured["ref"],
        ),
    )
    revised_page = workshop.library.search_page("one page source brief method", limit=8, refresh=True)
    revision_seconds = time.perf_counter() - revision_started
    head = workshop.library.head("personal", "source-brief-method")

    retirement_started = time.perf_counter()
    workshop.library.retire(revised_ref)
    retired_page = workshop.library.search_page("one page source brief method", limit=8, refresh=True)
    retirement_seconds = time.perf_counter() - retirement_started
    remaining_head = workshop.library.head("personal", "source-brief-method")

    no_change_started = time.perf_counter()
    no_change = workshop.learning_task(source)
    ready(workshop, no_change)
    note = produce(
        workshop,
        no_change,
        "No change: the observed feedback supports the current method.",
        "decision.md",
    )
    workshop.submit(
        no_change,
        {
            "op": "publish",
            "expected_context": workshop.state(no_change).context,
            "members": [
                {**{key: note[key] for key in ("ref", "path", "bytes", "media_type")}, "role": "decision"}
            ],
        },
    )
    finish(workshop, no_change, "grounded")
    no_change_seconds = time.perf_counter() - no_change_started
    if read is None:
        raise RuntimeError("The reuse fixture did not read its pinned asset")
    return {
        "format": 1,
        "evaluated_at": datetime.now(UTC).isoformat(),
        "model": "real FastEmbed multilingual-e5-large ONNX via SearchIndex",
        "source_task": source,
        "maintenance_task": maintenance,
        "feedback": feedback,
        "asset": asset,
        "formation_seconds": round(formed, 3),
        "formation_resources": workshop.next(source)["resources"],
        "reuse_search_seconds": round(search_seconds, 3),
        "reuse_search_first_names": first_names,
        "reuse_asset_read": {"status": read["status"], "asset_ref": read.get("result", {}).get("asset_ref")},
        "reuse_task": reuse_task,
        "reuse_seconds": round(reuse_seconds, 3),
        "reuse_resources": reuse_resources,
        "revision_seconds": round(revision_seconds, 3),
        "revision_head": head,
        "revision_search_names": [item["name"] for item in revised_page["matches"]],
        "retirement_seconds": round(retirement_seconds, 3),
        "remaining_head": remaining_head,
        "retirement_search_names": [item["name"] for item in retired_page["matches"]],
        "no_change_seconds": round(no_change_seconds, 3),
        "no_change_outcome": workshop.state(no_change).outcome,
        "source_history_unchanged": workshop.state(source).outcome == "complete",
        "unknown": {
            "human_review": (
                "Semantic pass decisions are executor-authored fixture judgments, not human review."
            ),
            "long_term_benefit": (
                "One local formation/reuse/revision/retirement cycle does not establish "
                "long-term or team benefit."
            ),
            "host_model_cost": (
                "No host model conversation, token count or currency billing is available locally."
            ),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Exercise the learning formation/reuse/revision/retirement path"
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(".evaluation/optimization-implementation/learning-eval"),
    )
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args(argv)
    result = _run(arguments.root)
    arguments.out.parent.mkdir(parents=True, exist_ok=True)
    arguments.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
