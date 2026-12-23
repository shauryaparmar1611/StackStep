"""Optional Edge smoke test. Set STACKSTEP_MODEL to exercise the live hint path."""
import csv
import json
import logging
import os
import sys
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server

from app import app
from activities import ACTIVITIES


def local_connections_only(event, args):
    if event == "socket.connect" and args[1][0] not in ("127.0.0.1", "::1"):
        raise RuntimeError("External connection in offline test")


sys.addaudithook(local_connections_only)
logging.getLogger("werkzeug").setLevel(logging.ERROR)
server = make_server("127.0.0.1", 0, app, threaded=True)
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}"


def check(page, width):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def local_assets_only(route):
        if urlsplit(route.request.url).hostname == "127.0.0.1":
            route.continue_()
        else:
            errors.append(route.request.url)
            route.abort()

    # Playwright routing also disables the HTTP cache.
    page.context.route("**/*", local_assets_only)
    for path in ("", "/prefix", "/infix-to-postfix", "/infix-to-prefix", "/postfix"):
        page.goto(url + path)
        page.reload()
        assert page.evaluate("""async () => {
            await document.fonts.ready;
            return document.fonts.check('16px "DM Sans"') &&
                   document.querySelector('svg.lucide') !== null &&
                   getComputedStyle(document.querySelector('.masthead')).display === 'flex';
        }""")
    live = bool(app.config["HINT_MODEL"])
    expect(page.locator(".ai-status")).to_have_text("Local AI ready" if live else "Preset hints")

    def answer(text):
        page.locator("#prediction").fill(text)
        page.get_by_role("button", name="Check answer").click()

    page.locator("#report > summary").click()
    page.locator(".export-panel summary").click()
    page.locator("#learner-code").fill("T1")
    page.locator("#record-notes").check()
    answer("7")
    answer("7 2")
    expect(page.locator("[data-compare]")).to_have_count(0)
    answer("-5")
    if width == 1280:
        page.evaluate("""() => {
            window.sawMotion = false;
            const tile = document.querySelector('[data-pop="right"]');
            const sample = () => {
                const transform = getComputedStyle(tile).transform;
                if (transform !== 'none' && Math.abs(new DOMMatrix(transform).m42) > 1)
                    window.sawMotion = true;
                else if (performance.now() < deadline) requestAnimationFrame(sample);
            };
            const deadline = performance.now() + 5000;
            requestAnimationFrame(sample);
        }""")
    page.locator("[data-compare]").click()
    expect(page.locator("[data-slot=left]")).to_have_text(["7", "7"])
    expect(page.locator("[data-slot=right]")).to_have_text(["2", "2"])
    if width == 1280:
        assert page.evaluate("window.sawMotion"), "No moving pop tile detected"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("[data-replay]").click()
    expect(page.locator(".operand-view:visible")).to_have_count(1)
    expect(page.locator("[data-replay]")).to_be_enabled()
    expect(page.locator("form[action='/twin']")).to_contain_text("4 11 -")
    note = "I got the subtraction part but i can never tell which comes off first."
    page.locator("#reasoning").fill(note)
    page.get_by_role("button", name="Get a hint").click()
    if live:
        expect(page.locator("aside.hint")).to_contain_text("Selected by local AI")
        expect(page.get_by_text("Try a pop-order follow-up", exact=False)).to_be_visible()
    answer("5")
    expect(page.locator("#hint-summary")).to_contain_text("× 1")
    expect(page.locator("#totals strong")).to_have_text(["67%", "1", "4", "1", "1"])
    page.locator(".export-panel summary").click()
    for enabled in (True, False):
        page.locator("#record-notes").set_checked(enabled)
        with page.expect_download() as download:
            page.locator("#download-report").click()
        rows = json.loads(download.value.path().read_text(encoding="utf-8"))["records"]
        assert len(rows) == 5 and rows[-1]["score"] == 2.75
        assert (note in str(rows)) == enabled
        with page.expect_download() as download:
            page.locator("#download-csv").click()
        assert download.value.suggested_filename == "StackStep-session-T1.csv"
        with download.value.path().open(encoding="utf-8-sig", newline="") as stream:
            records = list(csv.DictReader(stream))
        assert [row["prediction"] for row in records] == (["7", "7 2", "-5", "-5", "5"] if enabled else [""]*5)
        assert records[2]["observation"] == "operands_reversed"
        assert records[3]["note"] == (note if enabled else "")
        assert records[4]["hinted_this_step"] == "true"
    page.locator("#drill-form button").click()
    expect(page.locator(".exercise")).to_contain_text("Pop order" if live else "Operand placement")
    for index in range(3):
        expect(page.locator(".exercise")).to_contain_text(f"Drill {index+1}/3")
        a, b, op = page.locator(".tokens code").all_text_contents()
        assert op == "-"
        for value in (a, a+" "+b, str(int(a)-int(b))):
            answer(value)
        if index < 2:
            page.get_by_text("Next drill problem", exact=False).click()
    expect(page.locator("#progress-note")).to_contain_text("3 of 3")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator(".export-panel summary").click()
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#clear-report").click()
    expect(page.locator("#totals strong")).to_have_text(["—", "0", "0", "0", "0"])
    assert not errors, errors
    print("Practice flow passed", width, "live" if live else "preset")


def check_division(page):
    for mode, activity in ACTIVITIES.items():
        page.goto(f"{url}/{mode}")
        page.locator(".expression-picker summary").click()
        page.locator("#example").select_option(label=activity.examples[-1])
        page.get_by_role("button", name="Use example").click()
        expect(page.locator(".tokens")).to_contain_text("/")
        custom = ("24/(3*2)" if activity.conversion else
                  "/ 8 3" if activity.reverse else "8 3 /")
        for expression in (activity.examples[-1], custom):
            if expression == custom:
                page.locator(".expression-picker summary").click()
                page.locator("#custom-expression").fill(custom)
                page.get_by_role("button", name="Use expression").click()
            _, states = activity.solve(expression)
            for index, state in enumerate(states):
                prediction = page.locator("#prediction")
                if activity.conversion:
                    prediction.fill(" ".join(state.output))
                    page.locator("#operators").fill(" ".join(state.operators))
                else:
                    if index == len(states) - 1:
                        prediction.fill("2/7" if expression != custom else "3/8")
                        page.get_by_role("button", name="Check answer").click()
                        side = "left" if activity.reverse else "right"
                        expect(page.get_by_role("alert")).to_contain_text(f"{side} of the division slash")
                        if app.config["HINT_MODEL"]:
                            page.locator("#reasoning").fill(
                                "I used the first value I popped as the divisor." if activity.reverse else
                                "I used the first value I popped as the dividend.")
                        page.get_by_role("button", name="Get a hint").click()
                        expect(page.locator(".hint")).to_contain_text(f"{side} of the slash")
                        expect(page.locator(".hint")).to_contain_text(
                            "Selected by local AI" if app.config["HINT_MODEL"] else "Preset hint (fallback)")
                    prediction.fill(" ".join(map(str, state)))
                page.get_by_role("button", name="Check answer").click()
            expect(page.locator(".prediction h2")).to_contain_text("complete!")
            if activity.conversion:
                expected = {
                    (False, False): "24 3 / 2 *", (False, True): "24 3 2 * /",
                    (True, False): "* / 24 3 2", (True, True): "/ 24 * 3 2",
                }
                expect(page.locator(".converted-expression")).to_have_text(
                    expected[activity.reverse, expression == custom])


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
    for width in (1280, 375):
        page = browser.new_page(viewport={"width": width, "height": 800}, service_workers="block",
                                reduced_motion="reduce" if width == 375 else "no-preference")
        check(page, width)
        check_division(page)
        print("Division flow passed", width)
        page.close()
    browser.close()
server.shutdown()
