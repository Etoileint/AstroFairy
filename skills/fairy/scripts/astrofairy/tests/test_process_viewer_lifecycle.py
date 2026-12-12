from __future__ import annotations

import io
import json
import os
import socket
import subprocess
import sys
import threading
import time
import unittest
from contextlib import contextmanager, nullcontext, suppress
from typing import TYPE_CHECKING, Any
from unittest.mock import Mock, patch

from astrofairy import GraphRead, ViewerHost
from astrofairy._cli import main
from astrofairy._contracts import canonical
from astrofairy._errors import FairyError
from astrofairy._limits import LIMITS
from astrofairy._share_files import write_bundle
from astrofairy._viewer import ViewerApplication
from astrofairy._viewer_runtime import _control, _ControlInput, _Runtime, _start, _watch, present
from astrofairy.tests._process_task_support import ProcessTaskCase
from astrofairy.tests._viewer_support import LiveViewer

if TYPE_CHECKING:
    from pathlib import Path


class ProcessViewerLifecycleTests(ProcessTaskCase):
    def test_missing_native_protection_refuses_before_creating_files(self) -> None:
        target = self.home / "bundle.json"
        with patch("astrofairy._share_files.os", spec=["name"], name="incomplete") as native:
            native.name = "posix"
            with self.assertRaises(FairyError) as sharing:
                write_bundle(target, b"{}")
            with self.assertRaises(FairyError) as viewer:
                _Runtime(self.home)
        self.assertEqual(sharing.exception.code, "permission")
        self.assertEqual(viewer.exception.code, "permission")
        self.assertFalse(target.exists())
        self.assertFalse((self.home / "viewer_runtime").exists())

    def test_control_closes_independent_response_on_acknowledgement_failure(self) -> None:
        descriptor = {"port": 12345, "control": "private", "instance": "instance"}
        for status, raw in (
            (403, b"refused"),
            (200, b"x" * (LIMITS.http_max_request_body_size + 1)),
            (200, b"\xff"),
            (200, canonical({"instance": "another"})),
        ):
            with self.subTest(status=status, size=len(raw)):
                response = Mock(status=status)
                response.read.return_value = raw
                with patch("astrofairy._viewer_runtime.http.client.HTTPConnection") as connection:
                    connection.return_value.getresponse.return_value = response
                    with self.assertRaises(FairyError):
                        _control(descriptor, "/control/register")
                response.close.assert_called_once_with()
                connection.return_value.close.assert_called_once_with()
        response = Mock()
        response.read.side_effect = TimeoutError
        with patch("astrofairy._viewer_runtime.http.client.HTTPConnection") as connection:
            connection.return_value.getresponse.return_value = response
            with self.assertRaises(TimeoutError):
                _control(descriptor, "/control/register")
        response.close.assert_called_once_with()
        connection.return_value.close.assert_called_once_with()

    def test_control_input_reclamps_each_partial_read_without_a_new_budget(self) -> None:
        sock = Mock()
        with patch("astrofairy._viewer_runtime.time.monotonic", return_value=100) as clock:

            def progress(_buffer: Any) -> int:
                clock.return_value += 2
                return 1

            sock.makefile.return_value.readinto.side_effect = progress
            with _ControlInput(sock, 103) as stream:
                self.assertEqual(stream.readinto(bytearray(1)), 1)
                with self.assertRaises(FairyError) as caught:
                    stream.readinto(bytearray(1))
                self.assertEqual(caught.exception.code, "deadline")
                with self.assertRaises(FairyError):
                    stream.readinto(bytearray(1))
            self.assertEqual([call.args[0] for call in sock.settimeout.call_args_list], [3, 1])
            self.assertEqual(sock.makefile.return_value.readinto.call_count, 2)
            sock.makefile.return_value.close.assert_called_once_with()

    def test_partial_control_headers_cannot_renew_the_absolute_deadline(self) -> None:
        finished = threading.Event()
        with socket.socket() as listener:
            listener.bind((LIMITS.http_host, 0))
            listener.listen()
            descriptor = {"port": listener.getsockname()[1], "control": "private", "instance": "instance"}
            with patch("astrofairy._viewer_runtime.time.monotonic", return_value=100) as clock:

                def partial_response() -> None:
                    with listener.accept()[0] as connection, suppress(OSError):
                        connection.recv(LIMITS.http_max_request_body_size)
                        clock.return_value = 102
                        connection.sendall(b"HTTP/1.1 200 OK\r\nX-Partial: ")
                        finished.wait(0.05)
                        clock.return_value = 104
                        connection.sendall(b"unfinished")
                        finished.wait(5)

                server = threading.Thread(target=partial_response)
                server.start()
                started = time.perf_counter()
                try:
                    with self.assertRaises(FairyError) as caught:
                        _control(descriptor, "/control/register", deadline=103)
                    self.assertEqual(caught.exception.code, "deadline")
                    self.assertLess(time.perf_counter() - started, 1)
                finally:
                    finished.set()
                    server.join(timeout=2)
                    self.assertFalse(server.is_alive())

    def test_start_registration_retains_the_descriptor_wait_deadline(self) -> None:
        descriptor = {"store": "store", "model": "model", "instance": "instance"}
        runtime = Mock()
        runtime.lock.side_effect = [nullcontext(enter_result=True), nullcontext(enter_result=True)]
        runtime.read.side_effect = [None, None, descriptor]
        acknowledgement = {
            "format": 1,
            "instance": "instance",
            "client": "client",
            "token": "token",
            "task": self.task,
        }
        with (
            patch("astrofairy._viewer_runtime._Runtime", return_value=runtime),
            patch("astrofairy._viewer_runtime._spawn", return_value=Mock(poll=Mock(return_value=None))),
            patch("astrofairy._viewer_runtime.time.monotonic", side_effect=[100, 110]),
            patch("astrofairy._viewer_runtime.time.sleep"),
            patch("astrofairy._viewer_runtime._control", return_value=acknowledgement) as control,
        ):
            self.assertEqual(_start(self.home, self.task, descriptor), (descriptor, acknowledgement))
        self.assertEqual(control.call_args.kwargs["deadline"], 100 + LIMITS.frame_deadline_seconds)
        runtime.close.assert_called_once_with()

    def test_control_registration_uses_frame_bound_and_remaining_startup_deadline(self) -> None:
        descriptor = {"port": 12345, "control": "private", "instance": "instance"}
        response = Mock(status=200)
        response.read.return_value = canonical({"instance": "instance"})
        with patch("astrofairy._viewer_runtime.http.client.HTTPConnection") as connection:
            connection.return_value.getresponse.return_value = response
            _control(descriptor, "/control/register")
            self.assertLessEqual(connection.call_args.kwargs["timeout"], LIMITS.frame_deadline_seconds)
            self.assertGreater(connection.call_args.kwargs["timeout"], LIMITS.read_deadline_seconds)
            _control(descriptor, "/control/stop")
            self.assertLessEqual(connection.call_args.kwargs["timeout"], LIMITS.read_deadline_seconds)
            with patch("astrofairy._viewer_runtime.time.monotonic", return_value=100):
                _control(descriptor, "/control/register", deadline=103)
                self.assertEqual(connection.call_args.kwargs["timeout"], 3)
                connection.reset_mock()
                with self.assertRaises(FairyError) as caught:
                    _control(descriptor, "/control/register", deadline=100)
                self.assertEqual(caught.exception.code, "deadline")
                connection.assert_not_called()
            with patch("astrofairy._viewer_runtime.time.monotonic", return_value=100) as clock:

                def delayed_read(_size: int) -> bytes:
                    clock.return_value = 104
                    return canonical({"instance": "instance"})

                response.read.side_effect = delayed_read
                with self.assertRaises(FairyError) as late:
                    _control(descriptor, "/control/register", deadline=103)
                self.assertEqual(late.exception.code, "deadline")

    def test_no_host_mode_or_json_flag_does_not_grant_background_or_create_runtime(self) -> None:
        result = present(self.home, self.task, host=None)
        self.assertEqual(result["mode"], "text")
        self.assertFalse((self.home / "viewer_runtime").exists())
        absent = self.home.parent / "absent"
        with self.assertRaises(FairyError):
            present(absent, self.task, host=ViewerHost(lambda _h, _a: nullcontext()))
        self.assertFalse(absent.exists())

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_PATH"), "Native protected viewer backend")
    def test_reuse_requires_live_instance_challenge_and_registers_distinct_client(self) -> None:
        with LiveViewer(self.home, self.task) as live:
            previous = live.client
            with patch(
                "astrofairy._viewer_runtime._spawn", side_effect=AssertionError("No duplicate process")
            ):
                result = present(self.home, self.task, host=live.host)
            self.assertEqual(result["instance"], live.result["instance"])
            from urllib.parse import parse_qs, urlsplit  # noqa: PLC0415

            current = parse_qs(urlsplit(live.urls[-1]).fragment)
            self.assertNotEqual(current["client"][0], previous["client"])
            self.assertNotEqual(current["token"][0], previous["token"])

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_PATH"), "Native protected viewer backend")
    def test_explicit_stop_and_restart_change_all_credentials_without_changing_task(self) -> None:
        before = (self.home / "workshop.sqlite3").read_bytes()
        with LiveViewer(self.home, self.task) as first:
            old_instance, old_token = first.descriptor["instance"], first.client["token"]
        with LiveViewer(self.home, self.task) as second:
            self.assertNotEqual(second.descriptor["instance"], old_instance)
            status, _, _ = second.request("/v1/frame", {"q": {"kind": "issues"}}, token=old_token)
            self.assertEqual(status, 401)
        self.assertEqual(before, (self.home / "workshop.sqlite3").read_bytes())

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_PATH"), "Native protected viewer backend")
    def test_private_runtime_rejects_redirects_permissions_and_nonregular_descriptors(self) -> None:
        path = self.home / "viewer_runtime"
        path.mkdir(mode=0o755)
        path.chmod(0o755)
        with self.assertRaises(FairyError):
            _Runtime(self.home)
        path.chmod(0o700)
        fifo = path / "descriptor.json"
        os.mkfifo(fifo, mode=0o600)
        runtime = _Runtime(self.home)
        try:
            start = time.monotonic()
            with self.assertRaises(FairyError):
                runtime.read()
            self.assertLess(time.monotonic() - start, 1)
            fifo.unlink()
            fifo.symlink_to(self.home / "workshop.sqlite3")
            with self.assertRaises(FairyError):
                runtime.read()
        finally:
            runtime.close()

    def test_only_authenticated_lease_controls_monotonic_idle_not_wall_clock(self) -> None:
        with GraphRead.open(self.home, task=self.task) as reader:
            cut = reader.query({"kind": "issues"})["cut"]
        app = ViewerApplication(
            self.home, instance="a" * 32, control="b" * 64, store=cut["store"], model=cut["model"]
        )
        try:
            app.last_active = 100
            app.clients["client"] = "opaque-fixture", 130
            with patch("time.time", return_value=-100000):
                self.assertFalse(app.expired(130 + LIMITS.idle_exit_seconds - 0.01))
                self.assertTrue(app.expired(130 + LIMITS.idle_exit_seconds))
            self.assertFalse(app.expired(129))
            self.assertEqual(app.last_active, 100)
            app.origin = "http://127.0.0.1:12345"
            environment = {
                "REQUEST_METHOD": "POST",
                "PATH_INFO": "/v1/lease",
                "HTTP_HOST": "127.0.0.1:12345",
                "HTTP_AUTHORIZATION": "Bearer incorrect",
            }
            statuses: list[str] = []
            app(environment, lambda status, _headers: statuses.append(status))
            self.assertTrue(statuses[-1].startswith("401"))
            self.assertEqual(app.clients["client"][1], 130)
            environment["HTTP_AUTHORIZATION"] = "Bearer opaque-fixture"
            with patch("time.monotonic", return_value=125):
                app(environment, lambda status, _headers: statuses.append(status))
            self.assertTrue(statuses[-1].startswith("200"))
            self.assertEqual(app.clients["client"][1], 125 + LIMITS.lease_seconds)
        finally:
            app.close()

    def test_watchdog_bound_is_independent_of_busy_reader_and_blocked_close(self) -> None:
        with GraphRead.open(self.home, task=self.task) as reader:
            cut = reader.query({"kind": "issues"})["cut"]
        app = ViewerApplication(
            self.home, instance="a" * 32, control="b" * 64, store=cut["store"], model=cut["model"]
        )
        release, started = threading.Event(), threading.Event()
        future = threading.Thread(
            target=lambda: app.worker.call(lambda: (started.set(), release.wait(15))), daemon=True
        )
        future.start()
        self.assertTrue(started.wait(3))
        exit_codes: list[int] = []
        app.stop.set()
        try:
            with patch("astrofairy._viewer_runtime.os._exit", side_effect=exit_codes.append):
                monitor = threading.Thread(
                    target=_watch, args=(app, lambda: release.wait(15), threading.Event())
                )
                start = time.monotonic()
                monitor.start()
                monitor.join(LIMITS.shutdown_grace_seconds + 2)
                self.assertFalse(monitor.is_alive())
                self.assertEqual(exit_codes, [0])
                self.assertLess(time.monotonic() - start, LIMITS.shutdown_grace_seconds + 1)
        finally:
            release.set()
            future.join(3)
            app.close()

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_PATH"), "Native protected viewer backend")
    def test_bound_native_cli_has_no_token_in_output_and_no_host_falls_back_to_text(self) -> None:
        source = """import contextlib,sys
from astrofairy import ViewerHost
from astrofairy._cli import main
host=ViewerHost(lambda home,action:contextlib.nullcontext())
raise SystemExit(main(["--home",sys.argv[1],"view",sys.argv[2],"--no-open"],viewer_host=host))
"""
        result = subprocess.run(
            [sys.executable, "-B", "-c", source, str(self.home), self.task],
            capture_output=True,
            timeout=30,
            check=False,
            env=dict(os.environ),
        )
        try:
            self.assertEqual(result.returncode, 0)
            value = json.loads(result.stdout)
            self.assertEqual(value["status"], "running")
            runtime = _Runtime(self.home)
            try:
                descriptor = runtime.read()
            finally:
                runtime.close()
            self.assertIsNotNone(descriptor)
            self.assertTrue(
                descriptor["control"].encode() not in result.stdout + result.stderr,
                "A credential appeared in native output",
            )
        finally:
            runtime = _Runtime(self.home)
            try:
                descriptor = runtime.read()
            finally:
                runtime.close()
            if descriptor is not None:
                with suppress(FairyError, OSError):
                    _control(descriptor, "/control/stop")
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "astrofairy",
                "--home",
                str(self.home),
                "view",
                self.task,
                "--no-open",
            ],
            capture_output=True,
            timeout=30,
            check=False,
            env=dict(os.environ),
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["mode"], "text")

    def test_host_cannot_suppress_kernel_permission_refusal(self) -> None:
        @contextmanager
        def suppressing(_home: Path, _action: str) -> Any:
            try:
                yield
            except FairyError:
                return

        with (
            patch("astrofairy._viewer_runtime._start", side_effect=FairyError("permission", "Refused")),
            self.assertRaises(FairyError),
        ):
            present(self.home, self.task, host=ViewerHost(suppressing), no_open=True)

    def test_cli_graph_has_the_same_frame_and_no_writer_composition(self) -> None:
        query = self.home.parent / "query.json"
        query.write_bytes(canonical({"kind": "issues"}))
        output = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        with (
            patch("sys.stdout", output),
            patch("astrofairy._cli.Workshop", side_effect=AssertionError("No writer")),
        ):
            code = main(["--home", str(self.home), "graph", self.task, "--query", str(query)])
        self.assertEqual(code, 0)
        with GraphRead.open(self.home, task=self.task) as reader:
            expected = reader.query({"kind": "issues"})
        self.assertEqual(json.loads(output.buffer.getvalue()), expected)

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_PATH"), "Native protected viewer backend")
    def test_stop_acknowledgement_loss_remains_unknown_without_replaying(self) -> None:
        with LiveViewer(self.home, self.task) as live:
            actual = _control

            def lose_ack(*args: Any, **kwargs: Any) -> Any:
                actual(*args, **kwargs)
                raise OSError("Controlled response acknowledgement loss")

            with patch("astrofairy._viewer_runtime._control", side_effect=lose_ack) as effect:
                result = present(self.home, self.task, host=live.host, stop=True)
            self.assertEqual(result["status"], "unknown")
            self.assertEqual(effect.call_count, 1)
            for process in live.processes:
                process.wait(timeout=5)

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_PATH"), "Native protected viewer backend")
    def test_native_busy_reader_and_wall_clock_rollback_cannot_hold_viewer_after_stop(self) -> None:
        with GraphRead.open(self.home, task=self.task) as reader:
            cut = reader.query({"kind": "issues"})["cut"]
        before = (self.home / "workshop.sqlite3").read_bytes()
        source = r"""import time
from astrofairy._viewer import _Session
from astrofairy._viewer_runtime import main
def blocked(self,*args,**kwargs):
 p=self.reader._store.home/"viewer_runtime"/"fixture-reader-entered"
 p.write_bytes(b"entered");p.chmod(0o600)
 time.sleep(600)
_Session.read=blocked
time.time=lambda:-1000000
main()
"""
        process = subprocess.Popen(
            [sys.executable, "-B", "-c", source],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=dict(os.environ),
        )
        self.assertIsNotNone(process.stdin)
        process.stdin.write(canonical({"home": str(self.home), "store": cut["store"], "model": cut["model"]}))
        process.stdin.close()
        runtime = _Runtime(self.home)
        try:
            deadline = time.monotonic() + 15
            descriptor = runtime.read()
            while descriptor is None and time.monotonic() < deadline:
                time.sleep(0.05)
                descriptor = runtime.read()
            self.assertIsNotNone(descriptor)
            registration = _control(
                descriptor, "/control/register", {"instance": descriptor["instance"], "task": self.task}
            )
            live = LiveViewer(self.home, self.task)
            live.descriptor, live.client = descriptor, registration

            def blocked_request() -> None:
                try:
                    live.request("/v1/frame", {"q": {"kind": "issues"}})
                except (OSError, ValueError):
                    return

            request = threading.Thread(target=blocked_request, daemon=True)
            request.start()
            marker = self.home / "viewer_runtime" / "fixture-reader-entered"
            while not marker.exists() and time.monotonic() < deadline:
                time.sleep(0.05)
            self.assertTrue(marker.exists())
            start = time.monotonic()
            with suppress(OSError, FairyError):
                _control(descriptor, "/control/stop")
            self.assertEqual(process.wait(timeout=5), 0)
            self.assertLess(time.monotonic() - start, 4)
            request.join(3)
            self.assertEqual(before, (self.home / "workshop.sqlite3").read_bytes())
        finally:
            runtime.close()
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_PATH"), "Native protected viewer backend")
    def test_failed_private_open_closes_the_new_handle(self) -> None:
        runtime = _Runtime(self.home)
        actual = os.open
        opened: list[int] = []

        def observed(*args: Any, **kwargs: Any) -> int:
            fd = actual(*args, **kwargs)
            opened.append(fd)
            return fd

        try:
            with (
                patch("astrofairy._viewer_runtime.os.open", side_effect=observed),
                patch("astrofairy._viewer_runtime.os.fchmod", side_effect=OSError("Controlled failure")),
                self.assertRaises(OSError),
            ):
                runtime._open("failed.lock")
            self.assertEqual(len(opened), 1)
            for fd in opened:
                with self.assertRaises(OSError):
                    os.fstat(fd)
        finally:
            runtime.close()

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_PATH"), "Native protected viewer backend")
    def test_incomplete_connection_cannot_hold_explicit_stop(self) -> None:
        before = (self.home / "workshop.sqlite3").read_bytes()
        with (
            LiveViewer(self.home, self.task) as live,
            socket.create_connection(("127.0.0.1", live.descriptor["port"]), timeout=5) as slow,
        ):
            slow.sendall(b"GET /v1/frame HTTP/1.1\r\nHost:")
            start = time.monotonic()
            result = present(self.home, self.task, host=live.host, stop=True)
            self.assertIn(result["status"], {"stopping", "unknown"})
            for process in live.processes:
                self.assertEqual(process.wait(timeout=5), 0)
            self.assertLess(time.monotonic() - start, 4)
        self.assertEqual(before, (self.home / "workshop.sqlite3").read_bytes())

    def test_idle_close_and_termination_share_the_same_total_deadline(self) -> None:
        from types import SimpleNamespace  # noqa: PLC0415 - local deterministic supervisor fixture.

        clock = [100.0]
        due = clock[0] + LIMITS.idle_exit_seconds
        close_times: list[float] = []
        exit_times: list[float] = []

        class ClockEvent:
            stopped = False

            def wait(self, timeout: float) -> bool:
                if self.stopped:
                    return True
                clock[0] += timeout
                return False

            def set(self) -> None:
                self.stopped = True

        class Unfinished:
            def wait(self, timeout: float) -> bool:
                clock[0] += timeout
                return False

        app = SimpleNamespace(stop=ClockEvent(), expired=lambda now: now >= due, idle_deadline=lambda: due)
        with (
            patch("time.monotonic", side_effect=lambda: clock[0]),
            patch("threading.Thread", side_effect=lambda target, **_kwargs: SimpleNamespace(start=target)),
            patch(
                "astrofairy._viewer_runtime.os._exit", side_effect=lambda _code: exit_times.append(clock[0])
            ),
        ):
            _watch(app, lambda: close_times.append(clock[0]), Unfinished())
        self.assertTrue(
            close_times[0] < due and exit_times[0] <= due,
            "Grace was added after the total deadline: " + repr((close_times, exit_times, due)),
        )
