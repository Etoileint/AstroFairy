from __future__ import annotations

import http.client
import io
import logging
import os
import secrets
import stat
import subprocess
import sys
import threading
import time
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import urlencode

from astrofairy._contracts import canonical, object_value, parse_json
from astrofairy._errors import FairyError
from astrofairy._graph import GraphRead
from astrofairy._limits import LIMITS
from astrofairy._share_files import _open_existing, _parent, _private, _protected_io
from astrofairy._sharing import _lease

if TYPE_CHECKING:
    from collections.abc import Buffer, Callable, Iterator
    from contextlib import AbstractContextManager
    from socket import socket


@dataclass(frozen=True)
class ViewerHost:
    permission: Callable[[Path, str], AbstractContextManager[None]]
    opener: Callable[[str], None] | None = None


class _Runtime:
    def __init__(self, home: Path) -> None:
        if not Path("/proc/self/fd").is_dir():
            raise FairyError("permission", "Protected native viewer handles are unavailable")
        self.io = _protected_io()
        self.path = home.absolute() / "viewer_runtime"
        with _parent(self.path) as parent:
            with suppress(FileExistsError):
                os.mkdir(self.path.name, mode=0o700, dir_fd=parent)
            self.fd = os.open(
                self.path.name, os.O_RDONLY | self.io.O_DIRECTORY | self.io.O_NOFOLLOW, dir_fd=parent
            )
        try:
            self.check()
        except BaseException:
            os.close(self.fd)
            raise

    def check(self) -> None:
        value = os.fstat(self.fd)
        named = self.path.lstat()
        if (value.st_dev, value.st_ino) != (named.st_dev, named.st_ino) or (
            not stat.S_ISDIR(value.st_mode)
            or value.st_uid != self.io.geteuid()
            or stat.S_IMODE(value.st_mode) != 0o700
        ):
            raise FairyError("permission", "Viewer runtime requires a protected owned directory")

    def close(self) -> None:
        os.close(self.fd)

    def _open(self, name: str) -> int:
        self.check()
        fd = None
        try:
            try:
                fd = os.open(
                    name, os.O_RDWR | os.O_CREAT | os.O_EXCL | self.io.O_NOFOLLOW, 0o600, dir_fd=self.fd
                )
                self.io.fchmod(fd, 0o600)
                _private(os.fstat(fd))
            except FileExistsError:
                before = os.stat(name, dir_fd=self.fd, follow_symlinks=False)
                fd = _open_existing(self.fd, name, before)
            self.check()
            return fd
        except BaseException:
            if fd is not None:
                os.close(fd)
            raise

    @contextmanager
    def lock(self, name: str) -> Iterator[bool]:
        from filelock import lock_descriptor, unlock_descriptor  # noqa: PLC0415 - missing protection refuses startup.

        fd = self._open(name)
        acquired = False
        try:
            acquired = lock_descriptor(fd, blocking=False)
            yield acquired
        finally:
            if acquired:
                unlock_descriptor(fd)
            os.close(fd)

    def read(self) -> dict[str, Any] | None:
        self.check()
        try:
            before = os.stat("descriptor.json", dir_fd=self.fd, follow_symlinks=False)
        except FileNotFoundError:
            return None
        fd = _open_existing(self.fd, "descriptor.json", before)
        try:
            raw = os.read(fd, LIMITS.http_max_request_body_size + 1)
        finally:
            os.close(fd)
        if len(raw) > LIMITS.http_max_request_body_size:
            raise FairyError("permission", "Viewer descriptor exceeds its bound")
        try:
            value = object_value(parse_json(raw.decode("utf-8")))
        except (FairyError, UnicodeError) as exc:
            raise FairyError("permission", "Viewer descriptor is invalid") from exc
        if set(value) != {"format", "instance", "host", "port", "control", "store", "model"} or (
            type(value["format"]) is not int
            or value["format"] != 1
            or value["host"] != LIMITS.http_host
            or type(value["port"]) is not int
            or not 0 < value["port"] < 65536
            or any(not isinstance(value[k], str) for k in ("instance", "control", "store", "model"))
            or len(value["instance"]) != 32
            or len(value["control"]) != 64
        ):
            raise FairyError("permission", "Viewer descriptor is invalid")
        self.check()
        return value

    def write(self, value: dict[str, Any]) -> None:
        self.check()
        name = "descriptor-" + secrets.token_hex(16) + ".tmp"
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | self.io.O_NOFOLLOW, 0o600, dir_fd=self.fd)
        try:
            self.io.fchmod(fd, 0o600)
            data = canonical(value)
            with os.fdopen(fd, "wb", closefd=False) as stream:
                stream.write(data)
                stream.flush()
                os.fsync(fd)
            self.check()
            os.replace(name, "descriptor.json", src_dir_fd=self.fd, dst_dir_fd=self.fd)
            os.fsync(self.fd)
        finally:
            os.close(fd)

    def remove(self, instance: str) -> None:
        current = self.read()
        if current is not None and current["instance"] == instance:
            self.check()
            os.unlink("descriptor.json", dir_fd=self.fd)
            os.fsync(self.fd)


def _remaining(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise FairyError("deadline", "Viewer startup is unconfirmed; inspect before retrying")
    return remaining


class _ControlInput(io.RawIOBase):
    def __init__(self, sock: socket, deadline: float) -> None:
        self._socket = sock
        self._deadline = deadline
        self._source = sock.makefile("rb", buffering=0)

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: Buffer) -> int | None:
        self._socket.settimeout(_remaining(self._deadline))
        result = self._source.readinto(buffer)
        _remaining(self._deadline)
        return result

    def close(self) -> None:
        self._source.close()
        super().close()


def _control(
    descriptor: dict[str, Any],
    path: str,
    body: dict[str, Any] | None = None,
    *,
    deadline: float | None = None,
) -> dict[str, Any]:
    timeout = LIMITS.frame_deadline_seconds if path == "/control/register" else LIMITS.read_deadline_seconds
    local_deadline = time.monotonic() + timeout
    expires = local_deadline if deadline is None else min(local_deadline, deadline)

    class Response(http.client.HTTPResponse):
        def __init__(self, sock: socket, debuglevel: int = 0, method: str | None = None) -> None:
            super().__init__(sock, debuglevel=debuglevel, method=method)
            if self.fp is not None:
                self.fp.close()
            self.fp = io.BufferedReader(_ControlInput(sock, expires))

    connection = http.client.HTTPConnection(
        LIMITS.http_host, descriptor["port"], timeout=min(timeout, _remaining(expires))
    )
    connection.response_class = Response
    response: http.client.HTTPResponse | None = None
    try:
        data = None if body is None else canonical(body)
        headers = {"Authorization": "Bearer " + descriptor["control"]}
        if data is not None:
            headers["Content-Type"] = "application/json"
            headers["Content-Length"] = str(len(data))
        connection.connect()
        if connection.sock is None:
            raise FairyError("view_unavailable", "Viewer connection was not established")
        connection.sock.settimeout(min(timeout, _remaining(expires)))
        connection.request("POST", path, headers=headers)
        if data is not None:
            connection.sock.settimeout(_remaining(expires))
            connection.send(data)
        connection.sock.settimeout(min(timeout, _remaining(expires)))
        response = connection.getresponse()
        raw = response.read(LIMITS.http_max_request_body_size + 1)
        _remaining(expires)
        if response.status != 200 or len(raw) > LIMITS.http_max_request_body_size:
            raise FairyError("view_unavailable", "The viewer instance did not accept the control request")
        try:
            value = object_value(parse_json(raw.decode("utf-8")))
        except (FairyError, UnicodeError) as exc:
            raise FairyError("view_unavailable", "Viewer control acknowledgement was not verified") from exc
        if value.get("instance") != descriptor["instance"]:
            raise FairyError("view_unavailable", "The viewer instance challenge failed")
        return value
    finally:
        try:
            if response is not None:
                response.close()
        finally:
            connection.close()


def _spawn(home: Path, runtime: _Runtime, source: dict[str, Any]) -> subprocess.Popen[bytes]:
    suffix = secrets.token_hex(16)
    error_fd = os.open(
        "process-" + suffix + ".log",
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | runtime.io.O_NOFOLLOW,
        0o600,
        dir_fd=runtime.fd,
    )
    try:
        runtime.io.fchmod(error_fd, 0o600)
        temp = runtime.path / ("tmp-" + suffix)
        temp.mkdir(mode=0o700)
        environment = dict(os.environ)
        environment.update(ORT_DISABLE_TELEMETRY="1", PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(temp))
        process = subprocess.Popen(
            [sys.executable, "-B", "-c", "from astrofairy._viewer_runtime import main; main()"],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=error_fd,
            env=environment,
            start_new_session=True,
        )
    finally:
        os.close(error_fd)
    if process.stdin is None:
        raise FairyError("view_unavailable", "The viewer input channel is unavailable")
    try:
        with process.stdin as stream:
            stream.write(
                canonical({"home": str(home.absolute()), "store": source["store"], "model": source["model"]})
            )
    except OSError as exc:
        # No reaper starts until input admission succeeds: this child is still ours and unreaped.
        if process.poll() is None:
            process.kill()
        try:
            process.wait(timeout=LIMITS.shutdown_grace_seconds)
        except subprocess.TimeoutExpired:
            raise FairyError("view_unavailable", "Viewer startup cleanup is unconfirmed") from exc
        raise FairyError(
            "view_unavailable", "Viewer startup is unconfirmed; inspect before retrying"
        ) from exc
    threading.Thread(target=process.wait, name="astrofairy-view-reaper", daemon=True).start()
    return process


def _start(home: Path, task: str, source: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    runtime = _Runtime(home)
    try:
        with runtime.lock("launch.lock") as acquired:
            if not acquired:
                raise FairyError("view_unavailable", "Viewer startup is already in progress")
            descriptor = runtime.read()
            with runtime.lock("instance.lock") as idle:
                if idle:
                    if descriptor is not None:
                        if descriptor["store"] != source["store"] or descriptor["model"] != source["model"]:
                            raise FairyError("permission", "Stale runtime belongs to another source")
                        runtime.remove(descriptor["instance"])
                    descriptor = None
                elif descriptor is None:
                    raise FairyError("view_unavailable", "A viewer is starting; inspect before retrying")
                else:
                    process = None
            if idle:
                process = _spawn(home, runtime, source)
            deadline = time.monotonic() + LIMITS.frame_deadline_seconds
            while descriptor is None or process is not None:
                if process is not None and process.poll() is not None:
                    raise FairyError("view_unavailable", "Viewer startup did not complete")
                descriptor = runtime.read()
                if descriptor is not None:
                    break
                if time.monotonic() >= deadline:
                    raise FairyError("deadline", "Viewer startup is unconfirmed; inspect before retrying")
                time.sleep(LIMITS.watchdog_tick_seconds)
            if (
                descriptor is None
                or descriptor["store"] != source["store"]
                or descriptor["model"] != source["model"]
            ):
                raise FairyError("view_unavailable", "Viewer source identity differs")
            registration = _control(
                descriptor,
                "/control/register",
                {"instance": descriptor["instance"], "task": task},
                deadline=deadline,
            )
            if set(registration) != {"format", "instance", "client", "token", "task"} or (
                registration["task"] != task
                or type(registration["format"]) is not int
                or registration["format"] != 1
                or any(not isinstance(registration[k], str) for k in ("client", "token"))
            ):
                raise FairyError("view_unavailable", "Viewer registration was not verified")
            return descriptor, registration
    finally:
        runtime.close()


def present(
    home: Path,
    task: str,
    *,
    host: ViewerHost | None,
    no_open: bool = False,
    stop: bool = False,
) -> dict[str, Any]:
    with GraphRead.open(home, task=task) as reader:
        frame = reader.query({"kind": "issues"})
    fallback: dict[str, Any] = {
        "mode": "text",
        "task": task,
        "frame": frame,
        "reason": "Trusted background/browser authority is not supplied",
    }
    if host is None:
        return fallback
    observed: dict[str, Any] | None = None
    try:
        with _lease(host.permission(home, "stop" if stop else "view")):
            if stop:
                runtime = _Runtime(home)
                try:
                    descriptor = runtime.read()
                    if descriptor is None:
                        return {"mode": "text", "task": task, "status": "not_running"}
                    if (
                        descriptor["store"] != frame["cut"]["store"]
                        or descriptor["model"] != frame["cut"]["model"]
                    ):
                        raise FairyError("permission", "Viewer runtime belongs to another source")
                    try:
                        _control(descriptor, "/control/stop")
                    except (FairyError, OSError, http.client.HTTPException):
                        observed = {
                            "mode": "text",
                            "task": task,
                            "status": "unknown",
                            "reason": "Stop acknowledgement was not verified; inspect before another action",
                        }
                    else:
                        observed = {"mode": "text", "task": task, "status": "stopping"}
                finally:
                    runtime.close()
            else:
                if not no_open and host.opener is None:
                    return dict(fallback, reason="Trusted browser opener is not supplied")
                descriptor, registration = _start(home, task, frame["cut"])
                observed = {
                    "mode": "browser",
                    "task": task,
                    "status": "running",
                    "instance": descriptor["instance"],
                    "opened": False,
                    "recovery": "view " + task + " --no-open",
                }
                if not no_open and host.opener is not None:
                    url = (
                        "http://"
                        + LIMITS.http_host
                        + ":"
                        + str(descriptor["port"])
                        + "/#"
                        + urlencode(registration)
                    )
                    host.opener(url)
                    observed["opened"] = True
    except Exception:
        if observed is not None:
            return {
                "mode": "text",
                "task": task,
                "status": "unknown",
                "reason": "Host completion was not confirmed",
                "recovery": "view " + task + " --no-open",
            }
        raise
    if observed is None:
        raise FairyError("view_unavailable", "The host supplied no viewer outcome")
    return observed


def _watch(application: Any, close: Callable[[], None], finished: threading.Event) -> None:
    deadline = None
    while not application.stop.wait(LIMITS.watchdog_tick_seconds):
        idle_deadline = application.idle_deadline()
        if time.monotonic() + LIMITS.shutdown_grace_seconds >= idle_deadline:
            deadline = idle_deadline
            application.stop.set()
            break
    if deadline is None:
        deadline = time.monotonic() + LIMITS.shutdown_grace_seconds
    threading.Thread(target=close, name="astrofairy-view-close", daemon=True).start()
    if not finished.wait(max(0.0, deadline - time.monotonic())):
        # This is the exclusively spawned read-only viewer itself, never a saved PID.
        os._exit(0)


def serve(home: Path, *, store: str, model: str) -> None:
    from waitress import create_server, wasyncore  # type: ignore[import-untyped]  # noqa: PLC0415

    from astrofairy._viewer import ViewerApplication  # noqa: PLC0415 - process entry alone composes HTTP.

    runtime = _Runtime(home)
    try:
        with runtime.lock("instance.lock") as acquired:
            if not acquired:
                raise FairyError("view_unavailable", "A viewer already owns this runtime")
            if runtime.read() is not None:
                raise FairyError("view_unavailable", "Existing descriptor requires verified recovery")
            application = ViewerApplication(
                home, instance=secrets.token_hex(16), control=secrets.token_hex(32), store=store, model=model
            )
            socket_map: dict[Any, Any] = {}
            options = {
                name.removeprefix("http_"): getattr(LIMITS, name)
                for name in (
                    "http_host",
                    "http_port",
                    "http_threads",
                    "http_connection_limit",
                    "http_backlog",
                    "http_cleanup_interval",
                    "http_channel_timeout",
                    "http_max_request_header_size",
                    "http_max_request_body_size",
                    "http_channel_request_lookahead",
                    "http_clear_untrusted_proxy_headers",
                    "http_expose_tracebacks",
                    "http_log_socket_errors",
                    "http_inbuf_overflow",
                    "http_outbuf_overflow",
                    "http_outbuf_high_watermark",
                )
            }
            for logger in ("waitress", "waitress.queue"):
                logging.getLogger(logger).disabled = True
            server = create_server(application, map=socket_map, **options)
            application.origin = "http://" + LIMITS.http_host + ":" + str(server.effective_port)
            descriptor = {
                "format": 1,
                "instance": application.instance,
                "host": LIMITS.http_host,
                "port": int(server.effective_port),
                "control": application.control,
                "store": store,
                "model": model,
            }
            finished = threading.Event()
            runtime.write(descriptor)
            monitor = threading.Thread(
                target=_watch,
                args=(application, lambda: wasyncore.close_all(map=socket_map, ignore_all=True), finished),
                name="astrofairy-view-watchdog",
                daemon=True,
            )
            monitor.start()
            try:
                server.run()
            finally:
                application.stop.set()
                application.close()
                runtime.remove(application.instance)
                finished.set()
    finally:
        runtime.close()


def main() -> None:
    raw = sys.stdin.buffer.read(LIMITS.http_max_request_body_size + 1)
    value = object_value(parse_json(raw.decode("utf-8")))
    if len(raw) > LIMITS.http_max_request_body_size or set(value) != {"home", "store", "model"}:
        raise FairyError("invalid", "The internal process input is invalid")
    serve(Path(value["home"]), store=value["store"], model=value["model"])


if __name__ == "__main__":
    main()
