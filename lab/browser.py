"""Playwright UI smoke test for local files or the public Pages site."""
import argparse
import json
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = "https://nithingm.github.io/FeedbackAgents/"

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def check(browser,base,preview=False):
    page = browser.new_page(viewport=dict(width=1376,height=888), accept_downloads=True)
    errors, requests = [], []
    page.on("pageerror",lambda error: errors.append(str(error)))
    page.on("console",lambda msg: errors.append(msg.text[:140]) if msg.type=="error" else None)
    page.on("request",lambda r: requests.append((r.method,r.url)))
    page.goto(base)
    page.wait_for_selector(".chosen")
    page.evaluate("document.fonts.ready")
    assert page.locator(".cell").count()==400
    assert "90%" in page.inner_text("#metrics")
    assert page.locator("#service-rows strong").count()==8
    assert "240 of 320" in page.inner_text("#service-note")
    assert "80 requests failed" in page.inner_text("#service-note")
    if preview:
        page.screenshot(path=str(ROOT/"docs/lab/preview.png"))
    page.click("#run")
    page.locator("#status").filter(has_text="800 simulated runs").wait_for()
    page.click("[data-view=baseline]")
    assert page.locator(".cell.failed").count()==308
    page.click("[data-view=guarded]")
    assert page.locator(".cell.held").count()==40
    page.locator(".cell.chosen").press("ArrowRight")
    assert page.input_value("#case")=="F002"
    page.click(".cell[data-idx='280']")
    page.click("#inject")
    assert "receipt" in page.inner_text("#trace-note")
    assert "No second effect" in page.inner_text("#events")
    page.click("[data-mode=baseline]")
    assert "Ticket + Ticket" in page.inner_text("#decision")
    page.click("[data-mode=guarded]")
    with page.expect_download() as dl:
        page.click("#otlp")
    spans=json.loads(dl.value.path().read_bytes())["resourceSpans"][0]["scopeSpans"][0]["spans"]
    assert any(s["name"]=="tool.deduplicated" for s in spans)
    page.goto(base+"?fault=hallucination&case=F001#trace")
    page.locator("#trace-note").filter(has_text="invented consent").wait_for()
    assert "Denied" in page.inner_text("#decision")
    assert "1 calls" not in page.inner_text("#comparison")
    page.click("[data-mode=baseline]")
    assert "Ticket + Email" in page.inner_text("#decision")
    page.click("[data-mode=guarded]")
    assert "Ticket + Email" not in page.inner_text("#decision")
    page.click("nav a[href='#overview']")
    with page.expect_download() as dl:
        page.click("#export")
    report=json.loads(dl.value.path().read_bytes())
    recorded=json.loads((ROOT/"docs/lab/results.json").read_bytes())
    assert report["total"]==recorded["total"] and len(report["pairs"])==400
    page.click("summary")
    assert page.locator("tbody tr").count()==40
    page.fill("#in-rate","0")
    page.fill("#out-rate","0")
    assert "$0.0000" in page.inner_text("#cost")
    for width in [320,390,680,768,941,1024,1440]:
        page.set_viewport_size(dict(width=width,height=850))
        assert page.evaluate("document.documentElement.scrollWidth")<=width,width
    page.set_viewport_size(dict(width=390,height=840))
    page.select_option("#case","F011")
    page.select_option("#fault","outage")
    page.click("#inject")
    assert "Deferred" in page.inner_text("#comparison")
    assert all(method=="GET" and urlsplit(url).netloc==urlsplit(base).netloc for method,url in requests)
    assert not errors,errors
    print("Passed browser benchmark, matrix, keyboard, traces, consent, exports, model study, costs, mobile and origin checks.")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--channel")
    parser.add_argument("--public",action="store_true")
    parser.add_argument("--preview",action="store_true")
    args=parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(ROOT/"docs"))) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(channel=args.channel)
        try:
            check(browser,PUBLIC if args.public else f"http://127.0.0.1:{server.server_port}/",args.preview)
        finally:
            browser.close()
            server.shutdown()
