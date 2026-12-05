"""Optional Chromium smoke. Start the Observatory with the Rust backend first."""
import argparse
import json
from pathlib import Path
from urllib import error, request

from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--browser", help="operator-selected Chromium executable")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    origin = f"http://127.0.0.1:{args.port}"
    model = json.load(request.urlopen(origin + "/api/model", timeout=3))
    events = []
    assert model["backend"] == "Rust"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.browser)
        page = browser.new_page(viewport={"width": 1440, "height": 1080}, accept_downloads=True)
        page.on("pageerror", lambda exc: events.append(str(exc)))
        page.goto(origin)
        page.wait_for_function('document.querySelector("#initial").naturalWidth === 780')
        assert "Rust" in page.locator("#runtime").inner_text()
        assert page.locator("figure img").count() == 2
        assert page.locator("#metrics dt").count() == 10

        def download(label):
            with page.expect_download() as pending:
                page.get_by_role("button", name=label).click()
            return Path(pending.value.path()).read_bytes()

        first = json.loads(download("Export JSON"))
        assert first["schema"] == "phidesign.ir.v1"
        assert first["canvas"]["width"] == 780
        assert download("Export SVG").startswith(b"<svg")
        page.get_by_role("button", name="Next variation").click()
        page.get_by_text("780 × 960 px · Seed 370").wait_for()
        second = json.loads(download("Export JSON"))
        assert first["elements"][0]["box"] != second["elements"][0]["box"]
        page.get_by_label("Lightness").evaluate("(element) => { element.value = 0.44; }")
        with page.expect_response(lambda response: response.url.endswith("/api/generate") and response.ok):
            page.get_by_role("button", name="Generate design").click()
        page.get_by_text("1 accepted refinement steps").wait_for()
        page.screenshot(path=args.out / "observatory.png", full_page=True)
        page.get_by_label("Objective").select_option("responsive")
        page.get_by_label("Width (px)").fill("480")
        page.get_by_label("Height (px)").fill("800")
        page.get_by_role("button", name="Generate design").click()
        page.get_by_text("480 × 800 px · Seed 370").wait_for()
        assert page.locator("#grammar li").count() == 6
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        assert not events, events
        version = browser.version
        browser.close()
    for headers in ({"Origin": "http://other.invalid", "Content-Type": "application/json"},
                    {"Host": "other.invalid", "Origin": origin, "Content-Type": "application/json"}):
        req = request.Request(origin+"/api/generate", b"{}", headers)
        try:
            request.urlopen(req, timeout=3)
        except error.HTTPError as exc:
            assert exc.code == 403
        else:
            raise AssertionError("invalid Host or Origin accepted")
    receipt = {
        "schema": "phidesign.browser-smoke.v1", "chromium": version, "backend": "rust",
        "checkpoint_sha256": model["checkpoint_sha256"],
        "passed": ["initial and refined live renders", "ten metrics", "JSON and SVG downloads",
                   "seed changes learned bounding box", "visible contrast refinement",
                   "portrait-responsive brief", "390px layout",
                   "rejected incorrect Host and Origin", "no uncaught page errors"],
    }
    (args.out / "browser-smoke.json").write_text(
        json.dumps(receipt, sort_keys=True, separators=(",", ":"))+"\n", encoding="ascii")
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
