from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

_CSP_LISTENER = (
    "window.__viewerCSP=[];document.addEventListener('securitypolicyviolation',"
    "e=>window.__viewerCSP.push({directive:e.effectiveDirective,blocked:e.blockedURI}));"
)


def _wait(page: Any, expression: str, timeout: int = 15000) -> None:
    deadline = time.monotonic() + timeout / 1000
    while time.monotonic() < deadline:
        if page.evaluate("() => (" + expression + ")"):
            return
        page.wait_for_timeout(100)
    raise AssertionError("Browser observation did not reach the bounded condition")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    raw = sys.stdin.buffer.read(64 * 1024 + 1)
    if len(raw) > 64 * 1024:
        raise ValueError("Private browser configuration exceeds its test-tool bound")
    parameters = json.loads(raw)
    if type(parameters) is not dict or set(parameters) != {"url", "browser", "vendor"}:
        raise ValueError("Private browser configuration has unknown or missing fields")
    arguments.out.mkdir(mode=0o700, exist_ok=False)
    from playwright.sync_api import sync_playwright  # noqa: PLC0415 - optional isolated test tool

    url = parameters["url"]
    parsed = urlsplit(url)
    origin = parsed.scheme + "://" + parsed.netloc
    if parsed.scheme != "http" or parsed.hostname != "127.0.0.1":
        raise ValueError("Browser test requires the explicitly supplied local origin")
    result: dict[str, Any] = {
        "format": 1,
        "scope": "Controlled local browser checks; no human usability certification",
        "sandbox_requested": True,
        "external_requests": 0,
        "credential_in_network_url": False,
        "authenticated_data_requests": 0,
        "CSP_violations_normal": [],
        "page_error_types": [],
    }
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=parameters["browser"], headless=True, chromium_sandbox=True, timeout=15000
        )
        try:
            result["actual_browser_version"] = browser.version
            context = browser.new_context(
                viewport={"width": 1440, "height": 980}, service_workers="block", accept_downloads=False
            )

            def admission(route: Any) -> None:
                request = route.request
                if not request.url.startswith(origin + "/"):
                    result["external_requests"] += 1
                    route.abort()
                    return
                route.continue_()

            context.route("**/*", admission)
            page = context.new_page()
            page.on("pageerror", lambda error: result["page_error_types"].append(error.name))

            def request_observation(request: Any) -> None:
                secret = parse_qs(parsed.fragment)["token"][0]
                if secret in request.url:
                    result["credential_in_network_url"] = True
                if "/v1/" in request.url and request.headers.get("authorization", "").startswith("Bearer "):
                    result["authenticated_data_requests"] += 1

            page.on("request", request_observation)
            page.add_init_script(_CSP_LISTENER)
            page.goto(url, wait_until="networkidle", timeout=30000)
            _wait(page, "document.querySelector('#count').textContent.includes('facts')")
            if urlsplit(page.url).fragment:
                raise AssertionError("Bootstrap fragment was retained")
            if page.locator("#injected-viewer-node").count() != 0:
                raise AssertionError("Source label was interpreted as HTML")
            _wait(page, "document.getElementById('graph')._cyreg?.cy?.nodes().length>0")
            result["rendered_nodes"] = page.evaluate(
                "document.getElementById('graph')._cyreg.cy.nodes().length"
            )
            result["rendered_edges"] = page.evaluate(
                "document.getElementById('graph')._cyreg.cy.edges().length"
            )
            position = page.evaluate(
                """() => {
                    const n=document.getElementById('graph')._cyreg.cy.nodes()
                        .filter(n=>n.data('kind')==='plan')[0];
                    const p=n.renderedPosition(),r=document.getElementById('graph').getBoundingClientRect();
                    return {x:r.x+p.x,y:r.y+p.y};
                }"""
            )
            page.mouse.click(position["x"], position["y"])
            _wait(
                page,
                "document.querySelector('#selection').textContent==='plan' && "
                "document.querySelector('#detail').textContent.length>0",
            )
            result["actual_canvas_selection"] = page.locator("#selection").text_content()
            result["detail_is_text"] = page.locator("#detail").inner_text().startswith("{")
            page.get_by_role("button", name="Plan dependencies", exact=True).click()
            _wait(
                page,
                "document.querySelector('#plan').classList.contains('selected') && "
                "document.getElementById('graph')._cyreg.cy.edges().length===2 && "
                "document.getElementById('graph')._cyreg.cy.edges().every(e=>e.data('label')==='plan.depends_on')",
            )
            page.wait_for_timeout(500)
            result["plan_edge_kinds"] = page.evaluate(
                "document.getElementById('graph')._cyreg.cy.edges().map(e=>e.data('label'))"
            )
            if any(kind != "plan.depends_on" for kind in result["plan_edge_kinds"]):
                raise AssertionError("Plan mode included unrelated relationship kinds")
            page.get_by_role("button", name="Text view", exact=True).click()
            result["text_view_visible"] = page.locator("#text-view").is_visible()
            page.get_by_role("button", name="Issues & context", exact=True).click()
            page.wait_for_timeout(500)
            result["grid_layout_probe_ms"] = page.evaluate(
                """() => {
                    const cy=document.getElementById('graph')._cyreg.cy, start=performance.now();
                    cy.layout({name:'grid',padding:55,avoidOverlap:true}).run();
                    return performance.now()-start;
                }"""
            )
            page.screenshot(path=str(arguments.out / "viewer.png"), full_page=True)
            result["fragment_cleared"] = True
            result["CSP_violations_normal"] = page.evaluate("window.__viewerCSP")
            if result["CSP_violations_normal"] or result["credential_in_network_url"]:
                raise AssertionError("Normal browser security checks failed")
            failed_at: list[float] = []
            next_at: list[float] = []

            def transient_failure(route: Any) -> None:
                if not failed_at:
                    failed_at.append(time.monotonic())
                    route.fulfill(
                        status=503,
                        content_type="application/json",
                        body='{"format":1,"error":{"code":"view_unavailable"},"coverage":null}',
                    )
                else:
                    next_at.append(time.monotonic())
                    route.continue_()

            page.route(origin + "/v1/frame?*", transient_failure)
            _wait(page, "document.querySelector('#status').textContent.includes('Read unavailable')")
            result["retained_graph_during_failure"] = page.evaluate(
                "document.getElementById('graph')._cyreg.cy.nodes().length>0"
            )
            deadline = time.monotonic() + 22
            while not next_at and time.monotonic() < deadline:
                page.wait_for_timeout(100)
            if not next_at:
                raise AssertionError("The browser did not resume after its bounded backoff")
            result["observed_backoff_seconds"] = next_at[0] - failed_at[0]
            result["expected_backoff_seconds"] = page.evaluate(
                "window.astrofairySettings.poll_backoff_seconds"
            )
            if result["observed_backoff_seconds"] < result["expected_backoff_seconds"] - 0.25:
                raise AssertionError("The observed polling backoff was shorter than the supplied policy")
            page.unroute(origin + "/v1/frame?*", transient_failure)
            source = Path(parameters["vendor"]).read_bytes()
            # Supply mismatched globals around verbatim vendor bytes to reach its actual fallback.
            forced = (
                b"(function(globalThis,self){"
                + source
                + b";globalThis.cytoscape({headless:true,elements:[{data:{id:'probe'}}]});"
                b"})({Object:null},{Object:null});"
            )
            result["forced_fallback_fixture"] = {
                "sha256": hashlib.sha256(forced).hexdigest(),
                "vendor_sha256": hashlib.sha256(source).hexdigest(),
                "bytes": len(forced),
                "method": "Verbatim vendor inside lexical global/self object mismatch fixture",
            }
            negative = context.new_page()
            negative.add_init_script(_CSP_LISTENER)
            negative.route(
                "**/static/cytoscape.min.js",
                lambda route: route.fulfill(
                    status=200, content_type="text/javascript; charset=utf-8", body=forced
                ),
            )
            negative.goto(url, wait_until="networkidle", timeout=30000)
            _wait(negative, "document.querySelector('#text-view').hidden===false")
            result["forced_fallback_violations"] = negative.evaluate("window.__viewerCSP")
            result["forced_fallback_text_visible"] = negative.locator("#text-view").is_visible()
            if not any(row["blocked"] == "eval" for row in result["forced_fallback_violations"]):
                raise AssertionError("The actual vendor Function fallback did not reach the CSP refusal")
            result["status"] = "passed"
        finally:
            result.setdefault("status", "failed")
            (arguments.out / "result.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            browser.close()
    print("Controlled browser checks passed; results contain no bootstrap credentials")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001 - exception messages can contain the private bootstrap URL.
        print(
            json.dumps(
                {
                    "error": "browser_check_failed",
                    "exception_type": type(exc).__name__,
                    "fixture_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                }
            )
        )
        raise SystemExit(2 if isinstance(exc, ImportError) else 1) from None
