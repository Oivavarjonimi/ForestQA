"""Run an offline end-to-end approval through the real loopback server."""
import os
from http.server import ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from cloud.serve import Bridge
from cloud.simulator import simulation


def main():
    with simulation() as invoke, ThreadingHTTPServer(("127.0.0.1", 0), Bridge) as server:
        server.invoke, server.label = invoke, "Paikallinen simulaatio"
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
                page = browser.new_page()
                base = f"http://127.0.0.1:{server.server_port}"
                page.goto(base)
                expect(page.locator("#oracle-status")).to_have_text("FAIL")
                expect(page.locator("#approve")).to_be_disabled()
                page.click("#developer-toggle")
                for case, outcome in [("both-wrong", "REJECTED"), ("fixed", "APPROVED")]:
                    page.select_option("#developer-scenario", case)
                    page.click("#developer-approve")
                    expect(page.locator("#developer-outcome")).to_have_text(outcome)
                    expect(page.locator("#developer-erp-status")).to_have_text("PASS")
                    event_id = page.text_content("#developer-event-id")
                    expect(page.locator("#audit-" + event_id)).to_have_count(1)
                assert page.request.post(base + "/api/approve").status == 403
                browser.close()
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    main()
