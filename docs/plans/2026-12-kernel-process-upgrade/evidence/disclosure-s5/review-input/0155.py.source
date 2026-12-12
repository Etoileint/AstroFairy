from __future__ import annotations

import argparse
import os
import re
import sqlite3
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

from astrofairy._contracts import (
    ResourcePolicy,
    canonical,
    digest,
    object_value,
    parse_json,
    runtime_status,
    schema,
    task_spec_value,
)
from astrofairy._delivery import status as delivery_status
from astrofairy._documents import audit_document
from astrofairy._errors import FairyError, _CoreError
from astrofairy._limits import LIMITS
from astrofairy._maintenance import audit_state, backup_state, restore_state, verify_backup
from astrofairy._package_codec import KINDS
from astrofairy._presentation import controls, encode_response, read_document
from astrofairy._runtime import Workshop
from astrofairy._search import model_cache_path
from astrofairy._search import observations as search_observations
from astrofairy._share_files import write_bundle
from astrofairy._sharing import _lease
from astrofairy._store import sqlite_runtime

if TYPE_CHECKING:
    from astrofairy._sharing import SharingHost
    from astrofairy._viewer_runtime import ViewerHost


def _input(path: str) -> Any:
    if path == "-":
        data = sys.stdin.buffer.read(LIMITS.command_json_bytes + 1)
    else:
        with Path(path).open("rb") as stream:
            data = stream.read(LIMITS.command_json_bytes + 1)
    if len(data) > LIMITS.command_json_bytes:
        raise FairyError("limit", "Input exceeds the byte budget")
    return parse_json(data.decode("utf-8"))


def _failure(exc: Exception) -> dict[str, Any]:
    if isinstance(exc, FairyError):
        result = exc.as_dict()
        if isinstance(exc, _CoreError):
            result.update(controls(exc.controls, None))
        return result
    if isinstance(exc, sqlite3.Error):
        return {
            "error": "storage_failed",
            "message": "Storage operation failed; preserve data and inspect state before retrying",
            "sqlite_code": getattr(exc, "sqlite_errorcode", None),
            "sqlite_name": getattr(exc, "sqlite_errorname", None),
        }
    return {"error": "operation_failed", "message": type(exc).__name__}


def _candidate_validation(workshop: Workshop, ref: str) -> dict[str, Any]:
    try:
        task = workshop.validation_task(ref)
    except (FairyError, sqlite3.Error, OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        error = _failure(exc)
        raw_details = exc.controls if isinstance(exc, _CoreError) else None
        details = raw_details if isinstance(raw_details, dict) else {}
        certainty = details.get("committed", "unknown")
        if type(certainty) is not bool and certainty != "unknown":
            certainty = "unknown"
        state = "unknown"
        if certainty is False:
            state = "not_committed"
        elif certainty is True:
            state = "failed_after_commit"
        phase: dict[str, Any] = {
            "state": state,
            "committed": certainty,
            "error": error,
        }
        child = details.get("task")
        if not isinstance(child, str) or re.fullmatch(r"[a-f0-9]{32}", child) is None:
            child = None
        if child is not None:
            phase["task"] = child
        for key in ("commit", "transaction"):
            value = details.get(key)
            if isinstance(value, str) and len(value.encode("utf-8")) <= LIMITS.control_scalar_bytes:
                phase[key] = value
        recovery_command = "assets inspect " + ref
        if certainty is False:
            recovery_command = "assets validate " + ref
        elif child is not None:
            recovery_command = "next " + child
        return {
            "ref": ref,
            "status": "candidate",
            "committed": True,
            "partial": True,
            "error": error["error"],
            "message": "Candidate is retained; validation task preparation did not complete",
            "validation": phase,
            **({"validation_task": child} if child is not None else {}),
            "recovery": {
                "command": recovery_command,
                "inspect_before_retry": certainty is not False,
                "repropose": False,
            },
        }
    return {"ref": ref, "status": "candidate", "validation_task": task}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="astrofairy")
    parser.add_argument(
        "--home",
        type=Path,
        default=Path(os.environ.get("ASTROFAIRY_HOME", Path.home() / ".local/share/astrofairy")),
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("schema")
    doctor = commands.add_parser("doctor")
    doctor.add_argument(
        "--verify-search",
        action="store_true",
        help="Stream-verify the fixed model files without downloading, indexing or inference",
    )
    commands.add_parser("todos", help="List deferred learning decisions across all tasks")
    identity_parser = commands.add_parser("identity", help="Show adopted experience and fixed task sources")
    identity_parser.add_argument("--task")
    governance = commands.add_parser("governance", help="List adopted governance assets by scope")
    governance.add_argument("--scope", choices=["personal", "team"])
    commands.add_parser("audit-state", help="Read-only audit of recorded state and retained documents")
    backup = commands.add_parser("backup", help="Back up recorded state into a new directory")
    backup.add_argument("--out", required=True, type=Path)
    backup.add_argument(
        "--deadline",
        type=int,
        default=LIMITS.backup_deadline_seconds,
        help="Per-database backup progress deadline in seconds",
    )
    verify = commands.add_parser("verify-backup", help="Verify a completed recorded-state backup")
    verify.add_argument("directory", type=Path)
    restore = commands.add_parser("restore", help="Restore verified recorded state into a fresh home")
    restore.add_argument("directory", type=Path)
    restore.add_argument("--out", required=True, type=Path)
    read = commands.add_parser("read", help="Read a free fragment of an immutable response document")
    read.add_argument("document")
    read.add_argument("--task")
    read.add_argument("--pointer", default="")
    read.add_argument("--offset", type=int, default=0)
    read.add_argument("--limit", type=int, default=LIMITS.document_read_characters)
    audit = commands.add_parser("audit-document", help="Verify every reachable document block")
    audit.add_argument("document")
    audit.add_argument("--task")
    catalog = commands.add_parser("capabilities")
    catalog.add_argument("--query", default="")
    catalog.add_argument("--limit", type=int, default=LIMITS.catalog_default_limit)
    catalog.add_argument("--cursor")
    catalog.add_argument("--name", help="Read one complete current tool definition")
    start = commands.add_parser("start")
    start.add_argument("--request", required=True)
    start.add_argument("--input", action="append", type=Path, default=[])
    start.add_argument("--resources", help="JSON resource policy; defaults are shown by schema")
    start.add_argument("--read-only", action="store_true")
    start.add_argument("--spec", help="JSON with goal, criteria and assumptions")
    start.add_argument("--viewer", choices=["auto", "text", "browser"], default="auto")
    graph = commands.add_parser("graph", help="Read a fixed authorized process graph")
    graph.add_argument("task")
    graph.add_argument("--query", required=True)
    graph.add_argument("--cut")
    graph.add_argument("--cursor")
    viewing = commands.add_parser("view", help="Open an authorized read-only local process view")
    viewing.add_argument("task")
    view_mode = viewing.add_mutually_exclusive_group()
    view_mode.add_argument("--no-open", action="store_true")
    view_mode.add_argument("--stop", action="store_true")
    for name in ("next", "inspect", "deliver", "submit"):
        child = commands.add_parser(name)
        child.add_argument("task")
        if name == "inspect":
            inspection = child.add_mutually_exclusive_group()
            inspection.add_argument("--history", action="store_true")
            inspection.add_argument("--contract", help="Read one definition recorded for this task")
        if name == "deliver":
            child.add_argument("--expected-seq", type=int)
            child.add_argument(
                "--repair",
                action="store_true",
                help="Replace an invalid derived export after validating a fresh staging bag",
            )
        if name == "submit":
            child.add_argument("--file", default="-", help="Read a JSON command from file or stdin")
    prepare = commands.add_parser(
        "prepare-delivery",
        help="Capture explicit workspace members, publish the snapshot and run mechanical checks",
    )
    prepare.add_argument("task")
    prepare.add_argument("--members", required=True, help="JSON member plan")
    prepare.add_argument("--expected-seq", type=int)
    prepare.add_argument(
        "--expected-context",
        required=True,
        help="JSON file with the exact agreement, plan and confirmation epoch",
    )
    assets = commands.add_parser("assets").add_subparsers(dest="asset_command", required=True)
    assets.add_parser(
        "prepare",
        help="Explicitly prepare and verify the fixed retrieval model without building an index",
    )
    search = assets.add_parser("search")
    search.add_argument("query", nargs="?", default="")
    search.add_argument("--limit", type=int, default=LIMITS.search_page_default_limit)
    search.add_argument("--cursor")
    search.add_argument("--scope", choices=["personal", "team"])
    search.add_argument("--kind", choices=sorted(KINDS))
    search.add_argument(
        "--refresh",
        action="store_true",
        help="Explicitly build the retrieval projection (may prepare the fixed model)",
    )
    propose = assets.add_parser("propose")
    propose.add_argument("file")
    for name in ("prepare-share", "disclosure"):
        assets.add_parser(name).add_argument("file")
    for name in ("choice", "activate"):
        child = assets.add_parser(name)
        child.add_argument("--file", default="-", help="Original user decision as closed JSON")
    importing = assets.add_parser("import")
    importing.add_argument("file", type=Path)
    exporting = assets.add_parser("export")
    exporting.add_argument("file")
    exporting.add_argument("--out", required=True, type=Path)
    for name in ("inspect", "validate", "adopt", "retire"):
        child = assets.add_parser(name)
        child.add_argument("ref")
        if name == "adopt":
            child.add_argument("--task", required=True)
            child.add_argument("--status", choices=["trial", "stable"], default="trial")
    return parser


def _run(
    arguments: argparse.Namespace,
    *,
    sharing_host: SharingHost | None = None,
    viewer_host: ViewerHost | None = None,
) -> dict[str, Any]:
    if arguments.command == "schema":
        return schema()
    if arguments.command == "audit-state":
        return audit_state(arguments.home)
    if arguments.command == "backup":
        return backup_state(arguments.home, arguments.out, deadline_seconds=arguments.deadline)
    if arguments.command == "verify-backup":
        return verify_backup(arguments.directory)
    if arguments.command == "restore":
        return restore_state(arguments.directory, arguments.out)
    if arguments.command == "audit-document":
        return audit_document(arguments.home, arguments.document, task=arguments.task)
    if arguments.command == "read":
        return read_document(
            arguments.home,
            arguments.document,
            task=arguments.task,
            pointer=arguments.pointer,
            offset=arguments.offset,
            limit=arguments.limit,
        )
    if arguments.command == "identity":
        from astrofairy._runtime import identity  # noqa: PLC0415 - pure read does not compose a writer.

        return identity(arguments.home, task=arguments.task)
    if arguments.command == "graph":
        from astrofairy._graph import GraphRead  # noqa: PLC0415 - graph CLI remains a pure reader.

        with GraphRead.open(arguments.home, task=arguments.task) as reader:
            return reader.query(
                _input(arguments.query),
                cut=None if arguments.cut is None else _input(arguments.cut),
                cursor=arguments.cursor,
            )
    if arguments.command == "view":
        from astrofairy._viewer_runtime import present  # noqa: PLC0415 - no implicit background composition.

        try:
            return present(
                arguments.home,
                arguments.task,
                host=viewer_host,
                no_open=arguments.no_open,
                stop=arguments.stop,
            )
        except (FairyError, OSError, sqlite3.Error) as exc:
            result = present(arguments.home, arguments.task, host=None)
            result["reason"] = "Local viewer protection or runtime is unavailable"
            if not isinstance(exc, FairyError) or exc.code not in {"permission", "not_found"}:
                result.update(status="unknown", recovery="Inspect the local viewer before another action")
            return result
    if arguments.command == "doctor":
        home = arguments.home.resolve()
        ancestor = home
        while not ancestor.exists():
            ancestor = ancestor.parent
        writable = ancestor.is_dir() and os.access(ancestor, os.W_OK | os.X_OK)
        supported = sys.version_info >= (3, 12)
        incomplete = os.path.lexists(home / "restore.pending")
        runtime = runtime_status()
        sqlite = sqlite_runtime()
        delivery = delivery_status()
        return {
            "ready": supported
            and writable
            and not incomplete
            and runtime["ready"]
            and sqlite["ready"]
            and delivery["ready"],
            "restore_incomplete": incomplete,
            "runtime": runtime,
            "sqlite": sqlite,
            "delivery": delivery,
            "search": search_observations(model_cache_path(home), verify=arguments.verify_search),
            "python": sys.version.split()[0],
            "requires_python": ">=3.12",
            "home": str(home),
            "home_exists": home.exists(),
            "writable_parent": writable,
            "model": "conversation-host",
            "persistence": "The host must retain this directory between sessions",
        }
    if arguments.command in {"next", "inspect"}:
        from astrofairy._task_presentation import read_contract, read_task  # noqa: PLC0415 - pure reads never compose a writer.

        if arguments.command == "inspect" and arguments.contract is not None:
            return read_contract(arguments.home, arguments.task, arguments.contract)
        return read_task(
            arguments.home,
            arguments.task,
            next_step=arguments.command == "next",
            history=getattr(arguments, "history", False),
        )
    spec = None
    resources = None
    if arguments.command == "start":
        spec = object_value(_input(arguments.spec)) if arguments.spec is not None else {}
        resources = ResourcePolicy.parse(_input(arguments.resources)) if arguments.resources else None
        task_spec_value(
            arguments.request, spec, resources, ["reason", "read"] if arguments.read_only else None
        )
    if (
        arguments.command == "assets"
        and arguments.asset_command in {"prepare-share", "disclosure", "export"}
        and sharing_host is None
    ):
        raise FairyError("permission", "Sharing commands require a bound trusted host adapter")
    with Workshop(arguments.home, sharing_host=sharing_host) as workshop:
        if arguments.command == "todos":
            return {"todos": workshop.todos()}
        if arguments.command == "governance":
            return workshop.governance(arguments.scope)
        if arguments.command == "prepare-delivery":
            return workshop.prepare_delivery(
                arguments.task,
                _input(arguments.members),
                expected_context=object_value(_input(arguments.expected_context)),
                expected_seq=arguments.expected_seq,
            )
        if arguments.command == "capabilities":
            if arguments.name is not None:
                return workshop.describe(arguments.name)
            return workshop.catalog(arguments.query, arguments.limit, arguments.cursor)
        if arguments.command == "start":
            task = workshop.start(
                arguments.request,
                spec=spec,
                resources=resources,
                effects=["reason", "read"] if arguments.read_only else None,
                inputs=arguments.input,
            )
            result = workshop.next(task)
            if arguments.viewer != "text":
                from astrofairy._viewer_runtime import present  # noqa: PLC0415 - host permission precedes any background effects.

                try:
                    result["viewer"] = present(arguments.home, task, host=viewer_host)
                except (FairyError, OSError, sqlite3.Error, ValueError, TypeError, RuntimeError):
                    result["viewer"] = {
                        "mode": "text",
                        "reason": "Local viewer is unavailable",
                        "recovery": "view " + task,
                    }
            return result
        if arguments.command == "deliver":
            return workshop.deliver(
                arguments.task, expected_seq=arguments.expected_seq, repair=arguments.repair
            )
        if arguments.command == "submit":
            return workshop.submit(arguments.task, object_value(_input(arguments.file)))
        operation = arguments.asset_command
        library = workshop.library
        if operation == "prepare-share" and sharing_host is not None:
            request = object_value(_input(arguments.file))
            if set(request) != {"package_ref", "purpose"}:
                raise FairyError("invalid", "Share preparation requires only package_ref and purpose")
            context = sharing_host.read_context(request)
            return library.prepare_share(request["package_ref"], request["purpose"], context)
        if operation == "disclosure":
            return library.control("assets.disclosure", object_value(_input(arguments.file)))
        if operation == "prepare":
            return {
                "preparation": library.prepare(),
                "projection": {"state": "not_built"},
                "recovery": "assets search --refresh",
            }
        if operation in {"choice", "activate"}:
            return library.control("assets." + operation, object_value(_input(arguments.file)))
        if operation == "search":
            return library.search_page(
                arguments.query,
                arguments.limit,
                arguments.scope,
                arguments.kind,
                arguments.cursor,
                refresh=arguments.refresh,
            )
        if operation == "propose":
            ref = library.propose(object_value(_input(arguments.file)))
            return _candidate_validation(workshop, ref)
        if operation == "import":
            with arguments.file.open("rb") as stream:
                data = stream.read(LIMITS.command_json_bytes + 1)
            if len(data) > LIMITS.command_json_bytes:
                raise FairyError("limit", "Asset import exceeds its byte budget")
            ref = library.import_bundle(data)
            return {
                "ref": ref,
                "status": library.status(ref),
                "validation": {"command": "assets validate " + ref},
            }
        if operation == "inspect":
            view = library.view()
            return {
                "package": view.get(arguments.ref),
                "status": view.status(arguments.ref),
                "selection": view.metadata(arguments.ref),
            }
        if operation == "validate":
            return {"validation_task": workshop.validation_task(arguments.ref)}
        if operation == "adopt":
            library.adopt(arguments.ref, arguments.task, arguments.status)
            return {"ref": arguments.ref, "status": library.status(arguments.ref)}
        if operation == "retire":
            library.retire(arguments.ref)
            return {"ref": arguments.ref, "status": "retired"}
        if operation == "export" and sharing_host is not None:
            decision = object_value(_input(arguments.file))
            context = sharing_host.read_context({"decision": decision})
            data = library.export(decision, context)
            binding = {
                "decision": decision,
                "bundle_ref": digest(data),
                "bundle": parse_json(data.decode("utf-8")),
            }
            observed = None
            try:
                with _lease(sharing_host.output_permission(arguments.out, binding)):
                    observed = write_bundle(arguments.out, data)
            except Exception:
                if observed is not None:
                    return {
                        "path": str(arguments.out),
                        "status": "unknown",
                        "observed_status": observed["status"],
                        "error": "host_completion_failed",
                        "recovery": "Inspect the existing file read-only; do not repeat or overwrite it.",
                    }
                raise
            if observed is None:
                raise FairyError("view_unavailable", "The host supplied no observed file outcome")
            return observed
    raise FairyError("invalid", "Unknown operation")


def main(
    argv: list[str] | None = None,
    *,
    sharing_host: SharingHost | None = None,
    viewer_host: ViewerHost | None = None,
) -> int:
    arguments = _parser().parse_args(argv)
    try:
        result = _run(arguments, sharing_host=sharing_host, viewer_host=viewer_host)
    except (FairyError, sqlite3.Error, OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        result = _failure(exc)
    try:
        encoded = encode_response(
            arguments.home,
            result,
            task=None if arguments.command == "identity" else getattr(arguments, "task", None),
        )
    except (FairyError, OSError, sqlite3.Error):
        encoded = (
            canonical(
                {
                    "error": "projection_failed",
                    "message": "Response export failed; work may be recorded. Inspect before retrying.",
                    **controls(result, getattr(arguments, "task", None)),
                }
            )
            + b"\n"
        )
        sys.stdout.buffer.write(encoded)
        return 1
    sys.stdout.buffer.write(encoded)
    if "error" in result:
        return 1
    delivery = result.get("delivery")
    if isinstance(delivery, dict) and delivery.get("state") == "failed":
        return 1
    if result.get("status") in {"error", "unknown"}:
        return 1
    if arguments.command == "doctor" and result.get("ready") is False:
        return 1
    if "checks" in result and any(
        item["status"] != "ok" or item.get("result", {}).get("verdict") != "pass" for item in result["checks"]
    ):
        return 1
    return 0
