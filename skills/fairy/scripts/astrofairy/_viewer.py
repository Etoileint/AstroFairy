from __future__ import annotations

import hashlib
import hmac
import queue
import re
import secrets
import threading
import time
from collections import OrderedDict
from concurrent.futures import Future
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass, field
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import unquote_to_bytes

from astrofairy._contracts import canonical, content_ref, digest, object_value, parse_json
from astrofairy._documents import _describe, freeze
from astrofairy._errors import FairyError
from astrofairy._graph import GraphRead, _read_operation, validate
from astrofairy._limits import LIMITS
from astrofairy._presentation import _read_document_fragment

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable


_STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/static/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/static/style.css": ("style.css", "text/css; charset=utf-8"),
    "/static/cytoscape.min.js": ("cytoscape.min.js", "text/javascript; charset=utf-8"),
    "/static/THIRD_PARTY_NOTICES.txt": ("THIRD_PARTY_NOTICES.txt", "text/plain; charset=utf-8"),
    "/static/settings.js": ("settings.js", "text/javascript; charset=utf-8"),
}
_ROUTES = {
    "/v1/frame": ({"q"}, {"cut", "cursor"}),
    "/v1/record": ({"ref", "cut"}, set()),
    "/v1/document": ({"document", "cut"}, {"pointer", "offset", "limit"}),
    "/v1/assessment": ({"cut"}, set()),
}
_STATUS = {
    "invalid_query": 400,
    "invalid_ref": 400,
    "invalid_cut": 400,
    "unauthorized": 401,
    "forbidden": 403,
    "not_found": 404,
    "method_not_allowed": 405,
    "cursor_stale": 409,
    "cut_conflict": 409,
    "read_budget": 413,
    "source_unavailable": 503,
    "view_unavailable": 503,
    "integrity_failure": 503,
    "deadline": 503,
}
_CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
    "img-src 'self' data:; font-src 'self'; base-uri 'none'; form-action 'none'; "
    "frame-ancestors 'none'; object-src 'none'"
)


def _parameters(query: str) -> dict[str, str]:
    if len(query.encode("utf-8")) > LIMITS.http_max_query_bytes:
        raise FairyError("read_budget", "Request exceeds the query budget")
    result = {}
    for pair in query.split("&") if query else []:
        if "=" not in pair or re.search(r"%(?![0-9a-fA-F]{2})", pair):
            raise FairyError("invalid_query", "Query encoding is invalid")
        try:
            key, value = (
                unquote_to_bytes(item.replace("+", " ")).decode("utf-8", errors="strict")
                for item in pair.split("=", 1)
            )
        except UnicodeError as exc:
            raise FairyError("invalid_query", "Query encoding is invalid") from exc
        if key in result:
            raise FairyError("invalid_query", "Duplicate query fields are not permitted")
        result[key] = value
    return result


def _json(value: str, code: str = "invalid_query") -> Any:
    try:
        result = parse_json(value)
    except FairyError as exc:
        raise FairyError(code, "Structured query is invalid") from exc
    if canonical(result).decode("utf-8") != value:
        raise FairyError("invalid_query", "Structured query fields require canonical JSON")
    return result


def _integer(value: str) -> int:
    if re.fullmatch(r"0|[1-9][0-9]*", value) is None:
        raise FairyError("invalid_query", "Query integer is invalid")
    return int(value)


def _etag(data: bytes) -> str:
    return '"' + hashlib.sha256(data).hexdigest() + '"'


@dataclass
class _Session:
    task: str
    reader: GraphRead
    documents: OrderedDict[tuple[str, str], dict[str, Any]] = field(default_factory=OrderedDict)

    def read(
        self, home: Path, path: str, values: dict[str, str], method: str, conditional: str | None
    ) -> dict[str, Any]:
        required, optional = _ROUTES[path]
        if not required <= values.keys() or values.keys() - required - optional:
            raise FairyError("invalid_query", "Route query fields are invalid")
        cut = _json(values["cut"], "invalid_cut") if "cut" in values else None
        if "cut" in values:
            try:
                validate("CutRequest", cut)
            except FairyError as exc:
                raise FairyError("invalid_cut", "The cut is invalid") from exc
        with _read_operation() as (budget, deadline):
            if path == "/v1/frame":
                return self.reader.query(_json(values["q"]), cut=cut, cursor=values.get("cursor"))
            if path == "/v1/assessment":
                return self.reader.assessment(cut=cut)
            if path == "/v1/record":
                ref = _json(values["ref"], "invalid_ref")
                record = self.reader.resolve(ref, cut=cut)
                frame = self.reader.query({"kind": "record", "ref": ref}, cut=cut)
                value = {
                    "format": 1,
                    "cut": frame["cut"],
                    "ref": ref,
                    "coverage": frame["coverage"],
                    "integrity": frame["integrity"],
                }
                key = digest(canonical(frame["cut"])), digest(canonical(ref))
                handle = self.documents.get(key)
                if handle is None and method != "HEAD":
                    try:
                        if conditional is not None:
                            description = _describe(record, task=self.task, deadline=deadline, budget=budget)
                            candidate = dict(value, document=description)
                            if _etag(canonical(candidate)) == conditional:
                                return candidate
                        handle = freeze(home, record, task=self.task, deadline=deadline, budget=budget)
                    except (FairyError, OSError) as exc:
                        raise FairyError("view_unavailable", "The derived document is unavailable") from exc
                    self.documents[key] = handle
                    while len(self.documents) > LIMITS.cut_descriptor_cache_entries:
                        self.documents.popitem(last=False)
                if handle is None:
                    # Metadata is computable without creating a derived archive on HEAD.
                    return value
                return dict(value, document=handle)
            document = content_ref(values["document"], "document")
            # Always reauthenticate the source/cut, including cached derivatives and HEAD.
            self.reader.query({"kind": "issues"}, cut=cut)
            cut_key = digest(canonical(cut))
            handles = [
                v for (c, _r), v in self.documents.items() if c == cut_key and v["document"] == document
            ]
            owner = self.task if handles else self.reader.document_owner(document, cut=cut)
            if owner is None:
                raise FairyError("not_found", "The requested document is unavailable")
            offset = _integer(values.get("offset", "0"))
            limit = _integer(values.get("limit", str(LIMITS.document_read_characters)))
            if not 1 <= limit <= LIMITS.document_read_characters:
                raise FairyError("read_budget", "Document fragment exceeds its budget")
            result = _read_document_fragment(
                home,
                document,
                task=owner,
                pointer=values.get("pointer", ""),
                offset=offset,
                limit=limit,
                deadline=deadline,
                budget=budget,
            )
            return {"format": 1, "cut": cut, "result": result}


class _ReaderWorker:
    def __init__(self, home: Path, store: str, model: str) -> None:
        self.home, self.store, self.model = home, store, model
        self.sessions: dict[str, _Session] = {}
        self.pending: queue.Queue[tuple[Future[Any], Callable[[], Any]] | None] = queue.Queue(
            LIMITS.http_connection_limit
        )
        self.thread = threading.Thread(target=self._run, name="astrofairy-view-reader", daemon=True)
        self.thread.start()

    def _run(self) -> None:
        try:
            while (job := self.pending.get()) is not None:
                future, operation = job
                if future.set_running_or_notify_cancel():
                    try:
                        future.set_result(operation())
                    except Exception as exc:  # noqa: BLE001 - isolate failures across the Future boundary.
                        future.set_exception(exc)
        finally:
            for session in self.sessions.values():
                session.reader.close()
            self.sessions.clear()

    def call(self, operation: Callable[[], Any]) -> Any:
        future: Future[Any] = Future()
        try:
            self.pending.put_nowait((future, operation))
        except queue.Full as exc:
            raise FairyError("view_unavailable", "The reader queue is full") from exc
        try:
            return future.result(timeout=LIMITS.frame_deadline_seconds)
        except FutureTimeout as exc:
            future.cancel()
            raise FairyError("deadline", "The reader did not finish within its deadline") from exc

    def register(self, client: str, task: str) -> None:
        reader = GraphRead.open(self.home, task=task)
        try:
            frame = reader.query({"kind": "issues"})
            if frame["cut"]["store"] != self.store or frame["cut"]["model"] != self.model:
                raise FairyError("source_unavailable", "The source identity changed")
            self.sessions[client] = _Session(task, reader)
        except BaseException:
            reader.close()
            raise

    def discard(self, client: str) -> None:
        session = self.sessions.pop(client, None)
        if session is not None:
            session.reader.close()

    def close(self) -> None:
        try:
            self.pending.put_nowait(None)
        except queue.Full:
            return
        self.thread.join(timeout=LIMITS.shutdown_grace_seconds)


class ViewerApplication:
    def __init__(self, home: Path, *, instance: str, control: str, store: str, model: str) -> None:
        self.instance, self.control = instance, control
        self.origin = ""
        self.home = home
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.clients: dict[str, tuple[str, float]] = {}
        self.last_active = time.monotonic()
        self.worker = _ReaderWorker(home, store, model)

    def idle_deadline(self) -> float:
        with self.lock:
            idle_since = max([self.last_active, *[expiry for _token, expiry in self.clients.values()]])
            return idle_since + LIMITS.idle_exit_seconds

    def expired(self, now: float) -> bool:
        return now >= self.idle_deadline()

    def close(self) -> None:
        self.stop.set()
        self.worker.close()

    def _authenticate(self, environment: dict[str, Any], *, control: bool) -> str:
        authorization = environment.get("HTTP_AUTHORIZATION", "")
        if not isinstance(authorization, str) or not authorization.startswith("Bearer "):
            raise FairyError("unauthorized", "Authentication is required")
        supplied = authorization.removeprefix("Bearer ")
        if not supplied.isascii() or len(supplied) > LIMITS.control_scalar_bytes:
            raise FairyError("unauthorized", "Authentication is required")
        if control:
            if not hmac.compare_digest(supplied, self.control):
                raise FairyError("unauthorized", "Authentication is required")
            return "control"
        now = time.monotonic()
        with self.lock:
            for client, (token, expiry) in self.clients.items():
                if hmac.compare_digest(token, supplied) and expiry > now:
                    return client
        raise FairyError("unauthorized", "Authentication is required")

    def _registration(self, environment: dict[str, Any]) -> dict[str, Any]:
        size = _integer(environment.get("CONTENT_LENGTH", "0") or "0")
        if not 0 < size <= LIMITS.http_max_request_body_size:
            raise FairyError("invalid_query", "Registration body is invalid")
        if environment.get("CONTENT_TYPE", "").lower() != "application/json":
            raise FairyError("invalid_query", "Registration requires JSON")
        raw = environment["wsgi.input"].read(size + 1)
        if len(raw) != size:
            raise FairyError("invalid_query", "Registration body is incomplete")
        value = object_value(parse_json(raw.decode("utf-8")))
        if set(value) != {"instance", "task"} or value["instance"] != self.instance:
            raise FairyError("unauthorized", "Registration belongs to another instance")
        task = value["task"]
        if not isinstance(task, str) or re.fullmatch(r"[a-f0-9]{32}", task) is None:
            raise FairyError("invalid_query", "Registration task is invalid")
        # Capacity is reserved before the serialized trusted source operation.
        now = time.monotonic()
        with self.lock:
            expired = [c for c, (_t, expiry) in self.clients.items() if expiry <= now]
            for client in expired:
                self.clients.pop(client)
            if len(self.clients) >= LIMITS.max_clients:
                raise FairyError("read_budget", "The viewer client limit is reached")
            client, token = secrets.token_hex(16), secrets.token_urlsafe(32)
            self.clients[client] = token, now + LIMITS.frame_deadline_seconds
        try:

            def register() -> None:
                for old in expired:
                    self.worker.discard(old)
                self.worker.register(client, task)

            self.worker.call(register)
        except BaseException:
            with self.lock:
                self.clients.pop(client, None)
            raise
        with self.lock:
            now = time.monotonic()
            self.clients[client] = token, now + LIMITS.lease_seconds
            self.last_active = now
        return {"format": 1, "instance": self.instance, "client": client, "token": token, "task": task}

    def _dispatch(self, environment: dict[str, Any]) -> tuple[int, bytes | None, str, bool]:
        method = environment.get("REQUEST_METHOD", "")
        path = environment.get("PATH_INFO", "")
        raw_path = environment.get("REQUEST_URI", path).split("?", 1)[0]
        if len(raw_path.encode("utf-8")) > LIMITS.http_max_path_bytes:
            raise FairyError("read_budget", "Request path exceeds its budget")
        if raw_path != path or not isinstance(path, str) or "%" in path:
            raise FairyError("not_found", "The route is unavailable")
        if environment.get("HTTP_HOST") != self.origin.removeprefix("http://"):
            raise FairyError("forbidden", "The request origin is not permitted")
        origin = environment.get("HTTP_ORIGIN")
        if origin is not None and origin != self.origin:
            raise FairyError("forbidden", "The request origin is not permitted")
        if environment.get("HTTP_SEC_FETCH_SITE") not in {None, "same-origin", "none"}:
            raise FairyError("forbidden", "The request origin is not permitted")
        if environment.get("HTTP_TRANSFER_ENCODING"):
            raise FairyError("invalid_query", "Transfer encoding is not permitted")
        query = _parameters(environment.get("QUERY_STRING", ""))
        if path in _STATIC:
            if method not in {"GET", "HEAD"}:
                raise FairyError("method_not_allowed", "This route is read-only")
            if query or environment.get("CONTENT_LENGTH", "0") not in {"", "0"}:
                raise FairyError("invalid_query", "Static requests have no query or body")
            name, media = _STATIC[path]
            if name == "settings.js":
                settings = {
                    key: getattr(LIMITS, key)
                    for key in ("poll_seconds", "poll_backoff_seconds", "heartbeat_seconds")
                }
                data = b"window.astrofairySettings=Object.freeze(" + canonical(settings) + b");"
            else:
                data = (Path(__file__).parent / "viewer_static" / name).read_bytes()
            return 200, data, media, True
        if path not in _ROUTES and path not in {"/v1/lease", "/control/register", "/control/stop"}:
            raise FairyError("not_found", "The route is unavailable")
        control = path.startswith("/control/")
        client = self._authenticate(environment, control=control)
        if path in _ROUTES:
            if method not in {"GET", "HEAD"}:
                raise FairyError("method_not_allowed", "This route is read-only")
            if environment.get("CONTENT_LENGTH", "0") not in {"", "0"}:
                raise FairyError("invalid_query", "Read requests have no body")
            value = self.worker.call(
                lambda: self.worker.sessions[client].read(
                    self.home, path, query, method, environment.get("HTTP_IF_NONE_MATCH")
                )
            )
            data = canonical(value)
            if len(data) > LIMITS.http_max_data_response_bytes:
                raise FairyError("read_budget", "Representation exceeds its response budget")
            cold_head = path == "/v1/record" and "document" not in value
            return 200, data, "application/json; charset=utf-8", not cold_head
        if method != "POST":
            raise FairyError("method_not_allowed", "This route requires POST")
        if query:
            raise FairyError("invalid_query", "Control requests have no query")
        if path == "/control/register":
            return 200, canonical(self._registration(environment)), "application/json; charset=utf-8", False
        if environment.get("CONTENT_LENGTH", "0") not in {"", "0"}:
            raise FairyError("invalid_query", "This route has no body")
        if path == "/control/stop":
            self.stop.set()
            value = {"format": 1, "instance": self.instance, "status": "stopping"}
        else:
            now = time.monotonic()
            with self.lock:
                token, expiry = self.clients[client]
                if expiry <= now:
                    raise FairyError("unauthorized", "Authentication is required")
                self.clients[client] = token, now + LIMITS.lease_seconds
                self.last_active = now
            value = {"format": 1, "instance": self.instance, "lease_seconds": LIMITS.lease_seconds}
        return 200, canonical(value), "application/json; charset=utf-8", False

    def __call__(self, environment: dict[str, Any], start_response: Callable[..., Any]) -> Iterable[bytes]:
        try:
            status, data, media, etag_allowed = self._dispatch(environment)
        except Exception as exc:  # noqa: BLE001 - HTTP errors never expose exception text or headers.
            code = exc.code if isinstance(exc, FairyError) and exc.code in _STATUS else "view_unavailable"
            status, media, etag_allowed = _STATUS[code], "application/json; charset=utf-8", False
            data = canonical(
                {
                    "format": 1,
                    "error": {
                        "code": code,
                        "message": "The requested view is unavailable",
                        "retryable": code in {"source_unavailable", "view_unavailable", "deadline"},
                    },
                    "coverage": None,
                }
            )
        data = b"" if data is None else data
        headers = [
            ("Content-Type", media),
            ("Cache-Control", "no-store"),
            ("Content-Security-Policy", _CSP),
            ("X-Content-Type-Options", "nosniff"),
            ("Referrer-Policy", "no-referrer"),
            ("Cross-Origin-Resource-Policy", "same-origin"),
        ]
        if etag_allowed:
            etag = _etag(data)
            headers.append(("ETag", etag))
            if environment.get("HTTP_IF_NONE_MATCH") == etag:
                status = 304
        cold_head = (
            environment.get("REQUEST_METHOD") == "HEAD"
            and environment.get("PATH_INFO") == "/v1/record"
            and not etag_allowed
            and status == 200
        )
        if status != 304 and not cold_head:
            headers.append(("Content-Length", str(len(data))))
        start_response(str(status) + " " + HTTPStatus(status).phrase, headers)
        return [] if environment.get("REQUEST_METHOD") == "HEAD" or status == 304 else [data]
