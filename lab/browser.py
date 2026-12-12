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
    page.set_default_timeout(6000)
    page.wait_for_selector("#decision")
    page.evaluate("document.fonts.ready")
    assert "Unauthorized email blocked" in page.inner_text("#decision")
    page.click("[data-step='1']")
    assert "email_summary" in page.inner_text("#payload")
    page.click("#close")
    page.click("[data-step='3']")
    assert "Expected tools" in page.inner_text("#detail")
    page.click("#close")
    if preview:
        page.screenshot(path=str(ROOT/"docs/lab/preview.png"),full_page=True)
    page.click("#play")
    page.locator("#decision").filter(has_text="Planner").wait_for()
    page.click("#play")
    page.click("[data-change=repeat]")
    assert "Held for review" in page.inner_text("#outcomes")
    assert "plan=1111" in page.url
    page.reload()
    page.wait_for_selector("#decision")
    assert "Held for review" in page.inner_text("#outcomes")
    page.click("[data-change=consent]")
    page.click("[data-change=email]")
    assert page.locator(".outcome .good").count()==3
    page.click("#reset")
    page.click("[data-choice=lost_ack]")
    assert page.locator("[data-trace=retry] .effects i").count()==2
    assert page.locator("[data-trace=guarded] .effects i").count()==1
    page.click("[data-trace=guarded]")
    with page.expect_download() as dl:
        page.click("#otlp")
    spans=json.loads(dl.value.path().read_bytes())["resourceSpans"][0]["scopeSpans"][0]["spans"]
    assert any(s["name"]=="tool.deduplicated" for s in spans)
    page.keyboard.press("Escape")
    page.click("#record")
    page.click("#use")
    assert "FLAN-T5" in page.inner_text("#proposal")
    page.click("nav a[href='#bench']")
    page.wait_for_selector(".cell")
    page.click("#run")
    assert page.locator(".cell").count()==400
    recorded=json.loads((ROOT/"docs/lab/results.json").read_bytes())
    for key,expected in [("baseline",92),("retry",212),("guarded",360)]:
        page.select_option("#view",key)
        assert page.locator(".cell.good").count()==expected
    page.click("summary")
    page.fill("#in-rate","0")
    page.fill("#out-rate","0")
    assert page.inner_text("#cost").count("$0.0000")==3
    with page.expect_download() as dl:
        page.click("#export")
    pairs=json.loads(dl.value.path().read_bytes())["pairs"]
    for key in ("baseline","retry","guarded"):
        ref=recorded["retryOnly"] if key=="retry" else recorded["total"][key]
        assert sum(p[key]["pass"] for p in pairs)==ref["pass"]
        assert sum(len(p[key]["excess"]) for p in pairs)==ref["excess"]
    page.click("[data-fault=outage][data-open=F011]")
    page.wait_for_selector("#lab")
    assert page.input_value("#case")=="F011"
    assert "Held for review" in page.inner_text("#outcomes")
    page.click("nav a[href='#service']")
    page.click("[data-api=transient_timeout]")
    page.click("[data-id=F003]")
    assert "F003" in page.inner_text("#drawer-name")
    page.click("#close")
    page.click("nav a[href='#study']")
    page.click("[data-model=F002]")
    page.click("#use")
    assert page.input_value("#case")=="F002"
    for tab in ("bench","study","service","lab"):
        page.click(f"nav a[href='#{tab}']")
        page.wait_for_selector("#"+tab)
        if tab=="service":
            for i, expected in enumerate(["Ticket + Email","No action","Ticket","Ticket"]):
                page.locator("#turns button").nth(i).click()
                assert page.inner_text("#recommended")==expected
                if i==1:
                    assert "409" in page.inner_text("#turn-meta")
                    assert "History unchanged" in page.inner_text("#turn-meta")
                if i>=2:
                    assert "withdrew" in page.inner_text("#why")
        for width in [320,390,680,768,941,1024,1440]:
            page.set_viewport_size(dict(width=width,height=850))
            assert page.evaluate("document.documentElement.scrollWidth")<=width,(tab,width)
    page.set_viewport_size(dict(width=390,height=840))
    page.goto(base+"?fault=hallucination&case=F001#trace")
    page.wait_for_selector("#decision")
    page.click("[data-trace=guarded]")
    assert "consent_contact" in page.inner_text("#detail")
    assert all(method=="GET" and urlsplit(url).netloc==urlsplit(base).netloc for method,url in requests)
    assert not errors,errors
    print("Verified custom plans, model replay, trace export, all 1,200 runs, API cases, deep links and responsive layouts.")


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
