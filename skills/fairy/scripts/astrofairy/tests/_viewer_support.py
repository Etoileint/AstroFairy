from __future__ import annotations

import http.client
import json
import subprocess
from contextlib import nullcontext
from typing import TYPE_CHECKING, Any, Self, cast
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit

from astrofairy._contracts import canonical
from astrofairy._errors import FairyError
from astrofairy._viewer_runtime import ViewerHost, _control, _Runtime, _spawn, present

if TYPE_CHECKING:
    from pathlib import Path


class LiveViewer:
    def __init__(self, home: Path, task: str) -> None:
        self.home, self.task = home, task
        self.processes: list[subprocess.Popen[bytes]] = []
        self.urls: list[str] = []
        self.host = ViewerHost(lambda _home, _action: nullcontext(), self.urls.append)
        self.descriptor: dict[str, Any] = {}
        self.client: dict[str, str] = {}

    def __enter__(self) -> Self:
        def observed(*args: Any, **kwargs: Any) -> subprocess.Popen[bytes]:
            process = _spawn(*args, **kwargs)
            self.processes.append(process)
            return process

        with patch("astrofairy._viewer_runtime._spawn", side_effect=observed):
            self.result = present(self.home, self.task, host=self.host)
        runtime = _Runtime(self.home)
        try:
            self.descriptor = runtime.read() or {}
        finally:
            runtime.close()
        self.client = {key: value[0] for key, value in parse_qs(urlsplit(self.urls[-1]).fragment).items()}
        return self

    def __exit__(self, *_exc: object) -> None:
        try:
            if not self.processes or any(p.poll() is None for p in self.processes):
                _control(self.descriptor, "/control/stop")
        except (OSError, ValueError, FairyError):
            pass
        finally:
            for process in self.processes:
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    raise AssertionError(
                        "Viewer shutdown is unconfirmed; no signal sent to a concurrently reaped child"
                    ) from None

    def request(
        self,
        path: str,
        values: dict[str, Any] | None = None,
        *,
        method: str = "GET",
        token: str | None = None,
        body: bytes | None = None,
        headers: dict[str, str] | None = None,
        timeout: float = 15,
    ) -> tuple[int, dict[str, str], bytes]:
        query = urlencode(
            {k: v if isinstance(v, str) else canonical(v).decode("utf-8") for k, v in (values or {}).items()}
        )
        connection = http.client.HTTPConnection("127.0.0.1", self.descriptor["port"], timeout=timeout)
        merged = {"Authorization": "Bearer " + (self.client["token"] if token is None else token)}
        merged.update(headers or {})
        try:
            connection.request(method, path + ("?" + query if query else ""), body=body, headers=merged)
            response = connection.getresponse()
            return (
                response.status,
                {key.lower(): value for key, value in response.getheaders()},
                response.read(),
            )
        finally:
            connection.close()

    def frame(self, query: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
        status, _headers, body = self.request("/v1/frame", {"q": query or {"kind": "issues"}, **kwargs})
        if status != 200:
            raise AssertionError("Actual viewer frame request failed with status " + str(status))
        return cast("dict[str, Any]", json.loads(body))
