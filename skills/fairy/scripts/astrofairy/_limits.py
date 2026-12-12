from __future__ import annotations

import math
from dataclasses import dataclass, field, fields
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Hashable

MiB = 1024 * 1024
KiB = 1024


def _limit(value: Any, budget: str, unit: str, consumer: str) -> Any:
    return field(default=value, metadata={"budget": budget, "unit": unit, "consumer": consumer})


@dataclass(frozen=True)
class Limits:
    work_call_limit: int = _limit(1024, "B03", "registered calls", "task final work-call ceiling")
    work_call_warning: int = _limit(128, "B03", "registered calls", "task work-call warning")
    command_json_bytes: int = _limit(16 * MiB, "B07", "bytes", "CLI command and asset-import JSON input")
    content_bytes: int = _limit(256 * MiB, "B06", "bytes", "one captured content")
    task_capture_bytes: int = _limit(2 * 1024 * MiB, "B06", "bytes", "one task's unique captured content")
    stream_chunk_bytes: int = _limit(1 * MiB, "B06", "bytes", "streaming capture, hashing and export chunk")
    blob_bytes: int = _limit(16 * MiB, "B19", "bytes", "one in-memory blob or asset package")
    text_field_bytes: int = _limit(1 * MiB, "B08", "UTF-8 bytes", "ordinary semantic text fields")
    response_bytes: int = _limit(24 * KiB, "B09", "bytes", "CLI JSON response envelope")
    content_read_characters: int = _limit(24576, "B10", "Unicode characters", "content.read request ceiling")
    document_read_characters: int = _limit(24576, "B11", "Unicode characters", "free document read request")
    tool_definition_bytes: int = _limit(3 * MiB, "B12", "bytes", "one complete capability definition")
    schema_bytes: int = _limit(1 * MiB, "B13", "bytes", "one input/output JSON Schema")
    schema_states: int = _limit(65536, "B14", "visited states", "one schema reference-graph analysis")
    search_default_limit: int = _limit(8, "B15", "matches", "asset.search default short list")
    candidate_pool: int = _limit(
        100, "B15", "candidates per retrieval path", "hybrid retrieval candidate pool"
    )
    search_page_default_limit: int = _limit(50, "B16", "matches", "ordinary CLI search page default")
    search_max_results: int = _limit(200, "B16", "matches", "one search page ceiling")
    catalog_default_limit: int = _limit(12, "B18", "matches", "capability catalog default page")
    catalog_max_limit: int = _limit(100, "B18", "matches", "one capability catalog page ceiling")
    asset_content_bytes: int = _limit(16 * MiB, "B19", "UTF-8 bytes", "one non-workflow asset body")
    asset_summary_bytes: int = _limit(4 * KiB, "B20", "UTF-8 bytes", "one asset summary")
    capability_description_bytes: int = _limit(4 * KiB, "B21", "UTF-8 bytes", "one capability description")
    path_bytes: int = _limit(4096, "B24", "UTF-8 bytes", "one canonical relative path")
    path_segment_bytes: int = _limit(255, "B22", "UTF-8 bytes", "one portable path segment")
    media_type_bytes: int = _limit(512, "B22", "UTF-8 bytes", "one media type")
    machine_id_chars: int = _limit(80, "B23", "ASCII characters", "one machine identifier")
    capability_name_chars: int = _limit(128, "B23", "ASCII characters", "one capability name")
    error_bytes: int = _limit(4096, "B25", "bytes", "one public diagnostic")
    diagnostic_states: int = _limit(4096, "B25", "visited values", "one diagnostic traversal")
    control_scalar_bytes: int = _limit(128, "B26", "UTF-8 bytes", "one response control scalar")
    document_node_bytes: int = _limit(16 * KiB, "B27", "bytes", "one authenticated document node")
    document_chunk_characters: int = _limit(2048, "B28", "Unicode characters", "one document scalar chunk")
    document_fanout: int = _limit(16, "B29", "children", "one document tree node")
    document_cache_nodes: int = _limit(128, "B30", "nodes", "one document reader cache")
    document_key_prefix: int = _limit(16, "B31", "Unicode characters", "one key-navigation prefix")
    audit_text_characters: int = _limit(8192, "B32", "Unicode characters", "one full-audit text block")
    sqlite_busy_seconds: int = _limit(30, "B33", "seconds", "main, archive and audit SQLite connections")
    document_lock_seconds: int = _limit(30, "B34", "seconds", "archive initialization and writer admission")
    backup_busy_seconds: int = _limit(30, "B35", "seconds", "backup source and destination connections")
    backup_deadline_seconds: int = _limit(300, "B36", "seconds", "each database backup progress deadline")
    backup_pages: int = _limit(128, "B37", "pages per step", "SQLite native backup batch")
    backup_sleep_seconds: float = _limit(0.05, "B37", "seconds", "SQLite native backup busy sleep")
    backup_manifest_bytes: int = _limit(16 * KiB, "B38", "bytes", "one backup manifest")
    restore_chunk_bytes: int = _limit(1 * MiB, "B39", "bytes", "restore file copy chunk")
    install_timeout_seconds: int = _limit(600, "B40", "seconds", "development installation fixture command")
    handoff_json_bytes: int = _limit(16 * MiB, "B41", "bytes", "development handoff metadata")
    submission_bytes: int = _limit(1 * MiB, "B41", "bytes", "development submission document")
    delivery_lock_seconds: int = _limit(30, "B33", "seconds", "delivery directory serialization")
    model_prepare_lock_seconds: int = _limit(300, "B42", "seconds", "shared model-cache preparation")

    commit_bytes: int = _limit(67108864, "G01", "bytes", "sealed batch")

    commit_records: int = _limit(8192, "G02", "records", "sealed batch")

    commit_relations: int = _limit(32768, "G03", "relations", "sealed batch")

    commit_participants: int = _limit(256, "G04", "owner streams", "sealed batch")

    commit_existing_refs: int = _limit(65536, "G05", "existing reference uses", "sealed batch")

    plan_dependencies: int = _limit(4096, "G06", "dependency relations", "Plan dependency builder")

    read_scopes: int = _limit(256, "G07", "owner streams", "GraphRead verification accounting")

    read_ref_depth: int = _limit(64, "G08", "reference hops", "GraphRead verification accounting")

    read_ref_total: int = _limit(65536, "G09", "existing references", "GraphRead verification accounting")

    read_commit_bytes: int = _limit(268435456, "G10", "verified bytes", "GraphRead verification accounting")

    read_records_and_relations: int = _limit(
        262144, "G11", "verification work items", "GraphRead verification accounting"
    )

    plan_items: int = _limit(256, "V12", "registered items", "viewer/read adapter")

    call_link_refs: int = _limit(128, "V13", "registered items", "viewer/read adapter")

    node_page_default: int = _limit(50, "V14", "registered items", "viewer/read adapter")

    node_page_max: int = _limit(200, "V15", "registered items", "viewer/read adapter")

    relation_page_default: int = _limit(100, "V16", "registered items", "viewer/read adapter")

    relation_page_max: int = _limit(400, "V17", "registered items", "viewer/read adapter")

    label_characters: int = _limit(160, "V18", "registered items", "viewer/read adapter")

    read_deadline_seconds: int = _limit(5, "V19", "seconds", "viewer/read adapter")

    frame_deadline_seconds: int = _limit(30, "V20", "seconds", "viewer/read adapter")

    poll_seconds: int = _limit(2, "V21", "seconds", "viewer/read adapter")

    poll_backoff_seconds: int = _limit(15, "V22", "seconds", "viewer/read adapter")

    idle_exit_seconds: int = _limit(300, "V23", "seconds", "viewer/read adapter")

    max_clients: int = _limit(32, "V24", "registered items", "viewer/read adapter")

    lease_seconds: int = _limit(30, "V25", "seconds", "viewer/read adapter")

    heartbeat_seconds: int = _limit(10, "V26", "seconds", "viewer/read adapter")

    watchdog_tick_seconds: float = _limit(0.25, "V27", "seconds", "viewer/read adapter")

    shutdown_grace_seconds: int = _limit(2, "V28", "seconds", "viewer/read adapter")

    cut_descriptor_cache_entries: int = _limit(64, "V29", "registered items", "viewer/read adapter")

    query_roots_max: int = _limit(128, "V30", "registered items", "viewer/read adapter")

    query_depth_max: int = _limit(64, "V31", "registered items", "viewer/read adapter")

    http_host: str = _limit("127.0.0.1", "H32", "literal", "HTTP adapter configuration")

    http_port: int = _limit(0, "H33", "literal", "HTTP adapter configuration")

    http_threads: int = _limit(4, "H34", "worker threads", "HTTP adapter configuration")

    http_connection_limit: int = _limit(64, "H35", "connections", "HTTP adapter configuration")

    http_backlog: int = _limit(64, "H36", "pending connections", "HTTP adapter configuration")

    http_cleanup_interval: int = _limit(1, "H37", "seconds", "HTTP adapter configuration")

    http_channel_timeout: int = _limit(15, "H38", "seconds", "HTTP adapter configuration")

    http_max_request_header_size: int = _limit(16384, "H39", "bytes", "HTTP adapter configuration")

    http_max_request_body_size: int = _limit(16384, "H40", "bytes", "HTTP adapter configuration")

    http_channel_request_lookahead: int = _limit(0, "H41", "pipelined requests", "HTTP adapter configuration")

    http_clear_untrusted_proxy_headers: bool = _limit(
        value=True, budget="H42", unit="literal", consumer="HTTP adapter configuration"
    )

    http_expose_tracebacks: bool = _limit(
        value=False, budget="H43", unit="literal", consumer="HTTP adapter configuration"
    )

    http_log_socket_errors: bool = _limit(
        value=False, budget="H44", unit="literal", consumer="HTTP adapter configuration"
    )

    http_inbuf_overflow: int = _limit(16384, "H45", "bytes", "HTTP adapter configuration")

    http_outbuf_overflow: int = _limit(1048576, "H46", "bytes", "HTTP adapter configuration")

    http_outbuf_high_watermark: int = _limit(1048576, "H47", "bytes", "HTTP adapter configuration")

    http_max_query_bytes: int = _limit(4096, "H48", "bytes", "HTTP adapter configuration")

    http_max_path_bytes: int = _limit(256, "H49", "bytes", "HTTP adapter configuration")

    http_max_data_response_bytes: int = _limit(1048576, "H50", "bytes", "HTTP adapter configuration")

    browser_download_bytes: int = _limit(536870912, "T51", "bytes", "isolated browser preparation")

    browser_cache_bytes: int = _limit(2147483648, "T52", "bytes", "isolated browser preparation")

    def manifest(self) -> list[dict[str, Any]]:
        return [
            {
                "field": item.name,
                "budget": item.metadata["budget"],
                "value": getattr(self, item.name),
                "unit": item.metadata["unit"],
                "consumer": item.metadata["consumer"],
            }
            for item in fields(self)
        ]


LIMITS = Limits()


class Budget:
    def __init__(self, limits: Limits = LIMITS) -> None:
        self._limits = limits
        self._declarations = {item.name: item for item in fields(limits)}
        self._values: dict[str, int | float] = {}
        self._seen: dict[str, set[Hashable]] = {}
        self.exhausted = False

    def measure(self, name: str, value: float) -> None:
        from astrofairy._errors import FairyError  # noqa: PLC0415 - errors also consume Limits.

        if self.exhausted:
            raise FairyError("limit", "Operation budget is already exhausted")
        declaration = self._declarations.get(name)
        if declaration is None or declaration.metadata["unit"] == "literal":
            raise FairyError("invalid_contract", "Unknown operation budget field")
        maximum = getattr(self._limits, name)
        if type(value) not in {int, float} or (type(maximum) is int and type(value) is not int):
            raise FairyError("invalid", "Budget measurements require the declared numeric type")
        if (type(value) is float and not math.isfinite(value)) or value < 0:
            raise FairyError("invalid", "Budget measurement must be finite and nonnegative")
        if value > maximum:
            self.exhausted = True
            raise FairyError("limit", "Operation exceeds its declared budget", details={"budget": name})
        self._values[name] = max(value, self._values.get(name, 0))

    def charge(self, name: str, amount: float = 1) -> None:
        if type(amount) not in {int, float} or amount < 0:
            from astrofairy._errors import FairyError  # noqa: PLC0415

            raise FairyError("invalid", "Budget charge must be nonnegative")
        self.measure(name, self._values.get(name, 0) + amount)

    def snapshot(self) -> dict[str, int | float]:
        return dict(self._values)

    def charge_once(self, name: str, identity: Hashable, amount: float) -> None:
        if self.exhausted:
            self.charge(name, 0)
        seen = self._seen.setdefault(name, set())
        if identity not in seen:
            self.charge(name, amount)
            seen.add(identity)
