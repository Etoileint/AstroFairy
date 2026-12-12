from __future__ import annotations

import json
import os
import socket
import sqlite3
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

from astrofairy import GraphRead
from astrofairy._contracts import canonical, digest, task_spec_value
from astrofairy._errors import FairyError
from astrofairy._viewer_runtime import _control
from astrofairy.tests._process_support import captured_pair
from astrofairy.tests._process_task_support import ProcessTaskCase
from astrofairy.tests._viewer_support import LiveViewer


@unittest.skipUnless(os.name == "posix" and hasattr(os, "O_PATH"), "Native protected viewer backend")
class ProcessViewerHTTPTests(ProcessTaskCase):
    def setUp(self) -> None:
        super().setUp()
        self.plan()
        self.live = LiveViewer(self.home, self.task).__enter__()
        self.addCleanup(self.live.__exit__, None, None, None)

    def test_real_http_frame_matches_pure_reader_and_never_changes_graph(self) -> None:
        before = (self.home / "workshop.sqlite3").read_bytes()
        frame = self.live.frame()
        with GraphRead.open(self.home, task=self.task) as reader:
            expected = reader.query({"kind": "issues"}, cut=frame["cut"])
        self.assertEqual(frame, expected)
        self.assertEqual(before, (self.home / "workshop.sqlite3").read_bytes())
        self.assertFalse((self.home / "documents.sqlite3").exists())

    def test_cold_and_warm_head_etag_and_conditional_requests_authenticate(self) -> None:
        frame = self.live.frame()
        ref = frame["nodes"][0]["ref"]
        args = {"ref": ref, "cut": frame["cut"]}
        status, headers, body = self.live.request("/v1/record", args, method="HEAD")
        self.assertEqual((status, body), (200, b""))
        self.assertNotIn("etag", headers)
        self.assertFalse((self.home / "documents.sqlite3").exists())
        status, headers, body = self.live.request("/v1/record", args)
        self.assertEqual(status, 200)
        handle = json.loads(body)["document"]
        self.assertEqual(handle["task"], self.task)
        archive = (self.home / "documents.sqlite3").read_bytes()
        for method in ("GET", "HEAD"):
            actual, response, raw = self.live.request(
                "/v1/record", args, method=method, headers={"If-None-Match": headers["etag"]}
            )
            self.assertEqual((actual, raw), (304, b""))
            self.assertEqual(response["etag"], headers["etag"])
        status, warm, raw = self.live.request("/v1/record", args, method="HEAD")
        self.assertEqual((status, raw, warm["etag"]), (200, b"", headers["etag"]))
        self.assertEqual(warm["content-length"], headers["content-length"])
        status, _h, raw = self.live.request(
            "/v1/record",
            args,
            token="wrong",  # noqa: S106 - deliberately invalid credential
            headers={"If-None-Match": headers["etag"]},
        )
        self.assertEqual(status, 401)
        self.assertEqual(json.loads(raw)["error"]["code"], "unauthorized")
        self.assertEqual(archive, (self.home / "documents.sqlite3").read_bytes())

    def test_document_requires_exact_granted_cut_root_and_preserves_fragment_contract(self) -> None:
        frame = self.live.frame()
        args = {"ref": frame["nodes"][0]["ref"], "cut": frame["cut"]}
        _, _, raw = self.live.request("/v1/record", args)
        handle = json.loads(raw)["document"]
        status, _headers, raw = self.live.request(
            "/v1/document",
            {"document": handle["document"], "cut": frame["cut"], "offset": "0", "limit": "10"},
        )
        self.assertEqual(status, 200)
        fragment = json.loads(raw)["result"]
        self.assertEqual(fragment["task"], self.task)
        self.assertEqual((fragment["offset"], fragment["next_offset"]), (0, 10))
        self.assertEqual(fragment["integrity"], "selected")
        for values in [
            {"document": "0" * 64, "cut": frame["cut"]},
            {"document": handle["document"], "cut": frame["cut"], "limit": "24577"},
            {"document": handle["document"], "cut": None},
        ]:
            status, _, _ = self.live.request("/v1/document", values)
            self.assertIn(status, {400, 404, 413})

    def test_cold_conditional_record_never_recreates_evicted_derived_archive(self) -> None:
        frame = self.live.frame()
        args = {"ref": frame["nodes"][0]["ref"], "cut": frame["cut"]}
        status, headers, _body = self.live.request("/v1/record", args)
        self.assertEqual(status, 200)
        archive = self.home / "documents.sqlite3"
        archive.unlink()
        main = (self.home / "workshop.sqlite3").read_bytes()
        registration = _control(
            self.live.descriptor,
            "/control/register",
            {"instance": self.live.descriptor["instance"], "task": self.task},
        )
        for method, expected in (("HEAD", 200), ("GET", 304)):
            actual, response, raw = self.live.request(
                "/v1/record",
                args,
                method=method,
                token=registration["token"],
                headers={"If-None-Match": headers["etag"]},
            )
            self.assertEqual((actual, raw), (expected, b""))
            if method == "GET":
                self.assertEqual(response["etag"], headers["etag"])
            self.assertFalse(archive.exists())
        status, _, _ = self.live.request(
            "/v1/record",
            args,
            token="invalid",  # noqa: S106 - deliberately invalid credential
            headers={"If-None-Match": headers["etag"]},
        )
        self.assertEqual(status, 401)
        self.assertFalse(archive.exists())
        status, changed, _ = self.live.request(
            "/v1/record",
            args,
            token=registration["token"],
            headers={"If-None-Match": '"different"'},
        )
        self.assertEqual((status, changed["etag"]), (200, headers["etag"]))
        self.assertTrue(archive.exists())
        self.assertEqual(main, (self.home / "workshop.sqlite3").read_bytes())

    def test_conditional_record_reauthenticates_source_before_returning_cached_etag(self) -> None:
        frame = self.live.frame()
        args = {"ref": frame["nodes"][0]["ref"], "cut": frame["cut"]}
        status, headers, _ = self.live.request("/v1/record", args)
        self.assertEqual(status, 200)
        archive = (self.home / "documents.sqlite3").read_bytes()
        self.store.connection.execute("DELETE FROM graph_relations")
        status, _, raw = self.live.request("/v1/record", args, headers={"If-None-Match": headers["etag"]})
        self.assertEqual((status, json.loads(raw)["error"]["code"]), (503, "integrity_failure"))
        self.assertEqual(archive, (self.home / "documents.sqlite3").read_bytes())

    def test_fixed_captured_document_does_not_grant_source_future_history(self) -> None:
        pair = captured_pair(self.store)
        with LiveViewer(self.home, pair["child"].key) as live:
            ref = pair["shared"].reference("capture").value()
            frame = live.frame({"kind": "record", "ref": ref})
            status, _, raw = live.request(
                "/v1/document",
                {"document": pair["document"]["document"], "cut": frame["cut"], "pointer": "/task"},
            )
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(json.loads(raw)["result"]["text"]), pair["source"].key)
            status, _, _ = live.request(
                "/v1/record", {"ref": pair["shared"].reference("decision").value(), "cut": frame["cut"]}
            )
            self.assertEqual(status, 404)

    def test_current_assessment_is_separate_from_historical_frame(self) -> None:
        frame = self.live.frame()
        status, _, raw = self.live.request("/v1/assessment", {"cut": frame["cut"]})
        self.assertEqual(status, 200)
        assessment = json.loads(raw)
        identity = assessment.pop("identity")
        self.assertEqual(identity, digest(canonical(assessment)))
        self.assertIsNone(assessment["inputs"]["checker_registry"])
        self.assertEqual(assessment["export_observations"], [])
        self.assertEqual(assessment["coverage"]["status"], "partial")
        self.assertTrue(all(row["applicable"] is None for row in assessment["checks"]))
        self.assertNotIn("observed_at", frame)
        self.assertEqual(frame, self.live.frame(cut=frame["cut"]))

    def test_cursor_pages_keep_old_cut_after_plan_patch_and_reject_cross_client(self) -> None:
        query = {"kind": "issues", "node_limit": 1, "relation_limit": 1}
        frame = self.live.frame(query)
        cursor = frame["coverage"]["next_cursor"]
        self.assertIsNotNone(cursor)
        previous = self.view()
        old = next(item["ref"] for item in previous.plan["intents"] if item["key"] == "b")
        self.send(
            {
                "op": "plan.patch",
                "expected_agreement": previous.agreement,
                "base_plan": previous.plan["ref"],
                "reason": "Only rework b",
                "upsert": [{"key": "b", "intention": "Correct b", "revises": old}],
            }
        )
        following = self.live.frame(query, cursor=cursor)
        self.assertEqual(frame["cut"], following["cut"])
        self.assertNotEqual(frame["cut"], self.live.frame()["cut"])
        registration = _control(
            self.live.descriptor,
            "/control/register",
            {"instance": self.live.descriptor["instance"], "task": self.task},
        )
        status, _, raw = self.live.request(
            "/v1/frame", {"q": query, "cursor": cursor}, token=registration["token"]
        )
        self.assertEqual((status, json.loads(raw)["error"]["code"]), (409, "cursor_stale"))

    def test_wrong_host_origin_fetch_site_and_unauthorized_control_are_closed(self) -> None:
        for headers in [
            {"Host": "attacker.invalid"},
            {"Origin": "null"},
            {"Origin": "http://evil.invalid"},
            {"Sec-Fetch-Site": "cross-site"},
            {"Host": "localhost:" + str(self.live.descriptor["port"])},
        ]:
            status, response, _raw = self.live.request(
                "/v1/frame", {"q": {"kind": "issues"}}, headers=headers
            )
            self.assertEqual(status, 403)
            self.assertNotIn("access-control-allow-origin", response)
        for path in ("/control/register", "/control/stop"):
            status, _, _ = self.live.request(path, method="POST")
            self.assertEqual(status, 401)

    def test_strict_query_types_duplicate_encoding_unknown_and_body_fields(self) -> None:
        cases = [
            ("/v1/frame?q=%GG", None),
            ("/v1/frame?q=%FF", None),
            ("/v1/frame?q=x&q=y", None),
            ("/v1/frame?q=null", None),
            ("/v1/frame", {"q": {}, "scope": "team"}),
            ("/v1/frame", {"q": {"kind": "issues"}, "cut": None}),
            ("/v1/record", {"ref": None, "cut": self.live.frame()["cut"]}),
        ]
        for path, values in cases:
            with self.subTest(path=path, fields=values):
                status, _, _ = self.live.request(path, values)
                self.assertEqual(status, 400)
        status, _, _ = self.live.request("/v1/frame", {"q": {"kind": "issues"}}, body=b"x")
        self.assertEqual(status, 400)
        for method in ("PUT", "DELETE", "OPTIONS", "POST"):
            status, _, _ = self.live.request("/v1/frame", method=method)
            self.assertEqual(status, 405)

    def test_static_whitelist_csp_and_data_bounds_do_not_expose_runtime(self) -> None:
        for path in ("/", "/static/app.js", "/static/settings.js", "/static/cytoscape.min.js"):
            status, headers, _raw = self.live.request(path, token="irrelevant")  # noqa: S106 - public static route needs no credential
            self.assertEqual(status, 200)
            self.assertIn("script-src 'self'", headers["content-security-policy"])
            self.assertNotIn("unsafe-eval", headers["content-security-policy"])
            self.assertEqual(headers["referrer-policy"], "no-referrer")
        for path in (
            "/viewer_runtime/descriptor.json",
            "/static/../_viewer.py",
            "/v1/approve",
            "/v1/disclosure",
            "/%76%31/frame",
            "/static/manifest.json",
        ):
            status, _, _ = self.live.request(path)
            self.assertEqual(status, 404)
        status, _, _ = self.live.request("/v1/frame", {"q": "x" * 4097})
        self.assertEqual(status, 413)

    def test_private_other_task_record_is_uniform_not_found_without_value_or_owner_leak(self) -> None:
        other = self.commands.start(task_spec_value("PRIVATE-OTHER-TASK-SECRET", None), [])
        with GraphRead.open(self.home, task=other) as reader:
            private = reader.task_view().created
        frame = self.live.frame()
        for ref in (private, dict(private, key="unavailable")):
            status, _headers, raw = self.live.request("/v1/record", {"ref": ref, "cut": frame["cut"]})
            self.assertEqual(status, 404)
            self.assertTrue(b"PRIVATE-OTHER-TASK-SECRET" not in raw and other.encode() not in raw)

    def test_32_clients_are_bounded_and_registered_in_trusted_control_context(self) -> None:
        registrations = [self.live.client]
        registrations.extend(
            _control(
                self.live.descriptor,
                "/control/register",
                {"instance": self.live.descriptor["instance"], "task": self.task},
            )
            for _ in range(31)
        )
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(
                pool.map(
                    lambda c: self.live.request("/v1/frame", {"q": {"kind": "issues"}}, token=c["token"])[0],
                    registrations,
                )
            )
        self.assertEqual(results, [200] * 32)
        with self.assertRaises(FairyError):
            _control(
                self.live.descriptor,
                "/control/register",
                {"instance": self.live.descriptor["instance"], "task": self.task},
            )

    def test_raw_duplicate_host_and_transfer_body_never_gain_admission(self) -> None:
        port = self.live.descriptor["port"]
        raw = (
            "GET /v1/frame HTTP/1.1\r\nHost: 127.0.0.1:"
            + str(port)
            + "\r\nHost: evil.invalid\r\nConnection: close\r\n\r\n"
        ).encode()
        with socket.create_connection(("127.0.0.1", port), timeout=5) as connection:
            connection.sendall(raw)
            response = connection.recv(8192)
        self.assertTrue(response.startswith((b"HTTP/1.1 400", b"HTTP/1.1 403")))

    def test_invalid_cut_never_falls_back_to_latest_and_explicit_grant_is_not_json_authority(self) -> None:
        frame = self.live.frame()
        for cut in (dict(frame["cut"], store="0" * 32), dict(frame["cut"], proof="0" * 64)):
            status, _, raw = self.live.request("/v1/frame", {"q": {"kind": "issues"}, "cut": cut})
            self.assertIn(status, {400, 409})
            self.assertNotIn(b'"nodes"', raw)
        value = {"instance": self.live.descriptor["instance"], "task": self.task, "scope": "team"}
        status, _, _ = self.live.request(
            "/control/register",
            method="POST",
            token=self.live.descriptor["control"],
            body=canonical(value),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(status, 401)

    def test_same_cut_value_is_immutable_after_current_history_changes(self) -> None:
        frame = self.live.frame()
        old = deepcopy(frame)
        self.send({"op": "answer", "kind": "context", "message_id": "later", "text": "Later correction"})
        self.assertEqual(self.live.frame(cut=frame["cut"]), old)

    def test_cache_lock_uses_remaining_read_deadline_without_changing_graph(self) -> None:
        frame = self.live.frame()
        self.live.request("/v1/record", {"ref": frame["nodes"][0]["ref"], "cut": frame["cut"]})
        before = (self.home / "workshop.sqlite3").read_bytes()
        connection = sqlite3.connect(self.home / "documents.sqlite3", isolation_level=None)
        connection.execute("BEGIN IMMEDIATE")
        try:
            start = time.monotonic()
            status, _headers, _raw = self.live.request(
                "/v1/record", {"ref": frame["nodes"][-1]["ref"], "cut": frame["cut"]}
            )
            elapsed = time.monotonic() - start
            self.assertEqual(status, 503)
            self.assertLess(elapsed, 8)
            self.assertEqual(before, (self.home / "workshop.sqlite3").read_bytes())
        finally:
            connection.execute("ROLLBACK")
            connection.close()
