"""Optional end-to-end check in preset mode. Requires Playwright and Chromium."""
import os
from threading import Thread
from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server
from app import app

app.config["HINT_MODEL"] = None
server = make_server("127.0.0.1", 0, app)
Thread(target=server.serve_forever, daemon=True).start()

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    for width in (1280, 375):
        page = browser.new_page(viewport={"width": width, "height": 400})
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        expect(page.get_by_role("heading", name="Choose a practice mode")).to_be_visible()
        for mode in ("Postfix", "Prefix", "Infix to Postfix", "Infix to Prefix"):
            expect(page.get_by_role("link", name=mode, exact=True)).to_be_visible()
        page.get_by_role("link", name="Postfix", exact=True).click()
        field = page.locator("#prediction")

        def answer(value):
            field.fill(value)
            page.get_by_text("Check answer", exact=False).click()

        def fits():
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

        def submit_while_scrolled(control, press_enter=False):
            control.evaluate("element => element.scrollIntoView({block: 'center'})")
            previous_y = page.evaluate("scrollY")
            assert previous_y > 0, "The test must start below the top of the page"
            with page.expect_navigation(wait_until="load"):
                if press_enter:
                    control.press("Enter")
                else:
                    control.click()
            position = page.evaluate("""() => new Promise(resolve => {
                requestAnimationFrame(() => resolve({
                    y: scrollY, maxY: document.scrollingElement.scrollHeight - innerHeight
                }));
            })""")
            expected_y = min(previous_y, position["maxY"])
            assert expected_y > 0, "The result page must still be scrollable"
            assert abs(position["y"] - expected_y) <= 1, (
                f"{width}px: expected scroll position {expected_y}, got {position['y']}"
            )

        fits()
        page.get_by_role("button", name="Switch to light mode").click()
        expect(page.locator("html")).to_have_attribute("data-theme", "light")
        check = page.get_by_role("button", name="Check answer")
        answer("7")
        expect(page.locator("html")).to_have_attribute("data-theme", "light")
        page.get_by_role("button", name="Switch to dark mode").click()
        field.fill("7, 2")
        submit_while_scrolled(field, press_enter=True)
        expect(field).to_be_focused()
        field.fill("[-5]")
        submit_while_scrolled(check)
        expect(page.get_by_role("alert")).to_contain_text("Try again")
        expect(field).to_be_focused()
        submit_while_scrolled(page.get_by_role("button", name="Get a hint"))
        expect(page.get_by_role("status")).to_contain_text("first number")
        expect(field).to_be_focused()
        expect(page.locator(".stack code")).to_have_text(["7", "2"])
        expect(page.locator('[aria-current="step"]')).to_have_text("-")
        fits()
        field.fill("[5]")
        submit_while_scrolled(check)
        page.get_by_text("Next exercise").click()
        for value in ["2", "2 7", "-5"]:
            answer(value)
        page.get_by_text("Next exercise").click()
        fits()
        for value in ["2", "2 3", "2 3 4"]:
            answer(value)
        help_choice = page.get_by_label("Kind of hint")
        help_choice.select_option("keep")
        submit_while_scrolled(page.get_by_role("button", name="Get a hint"))
        expect(help_choice).to_have_value("keep")
        expect(page.get_by_role("status")).to_contain_text("Preset hint (fallback)")
        expect(page.get_by_role("status")).to_contain_text("two rightmost entries")
        expect(page.locator(".stack code")).to_have_text(["2", "3", "4"])
        for value in ["2 12", "14"]:
            answer(value)
        expect(page.get_by_text("Lesson complete!")).to_be_visible()
        page.get_by_text("Practice again").click()
        expect(page.locator(".stack")).to_contain_text("Empty stack")

        tabs = page.get_by_role("navigation", name="Practice modes")
        tabs.get_by_role("link", name="Prefix", exact=True).click()
        expect(page.get_by_role("button", name="Switch to light mode")).to_be_visible()
        expect(page.get_by_text("Read right to left.", exact=False)).to_be_visible()
        expect(page.locator('[aria-current="step"]')).to_have_text("2")
        for value in ["2", "2 7", "5"]:
            answer(value)
        expect(page.get_by_text("Exercise complete!")).to_be_visible()

        for tab, expression, answers in (
            ("Prefix", "* -3 4", ["4", "4 -3", "-12"]),
            ("Postfix", "-3 4 *", ["-3", "-3 4", "-12"]),
        ):
            tabs.get_by_role("link", name=tab, exact=True).click()
            page.get_by_text("Choose an example or enter your own").click()
            page.get_by_label("Custom expression", exact=True).fill(expression)
            page.get_by_role("button", name="Use expression").click()
            expect(page.get_by_text("Custom exercise", exact=True)).to_be_visible()
            for value in answers:
                answer(value)
            expect(page.get_by_text("You finished with -12 on the stack.")).to_be_visible()
            fits()

        def conversion_answer(output, operators):
            page.get_by_label("Output prediction").fill(output)
            page.get_by_label("Operator stack prediction").fill(operators)
            check.click()

        for tab, example_rows, custom_rows in (
            ("Infix to Postfix",
             [("A", ""), ("A", "+"), ("A B", "+"), ("A B", "+ *"),
              ("A B C", "+ *"), ("A B C * +", "")],
             [("", "("), ("-2", "("), ("-2", "( +"), ("-2 3", "( +"), ("-2 3 +", "")]),
            ("Infix to Prefix",
             [("C", ""), ("C", "*"), ("B C", "*"), ("* B C", "+"),
              ("A * B C", "+"), ("+ A * B C", "")],
             [("", ")"), ("3", ")"), ("3", ") +"), ("-2 3", ") +"), ("+ -2 3", "")]),
        ):
            link = tabs.get_by_role("link", name=tab, exact=True)
            link.click()
            expect(link).to_have_attribute("aria-current", "page")
            expect(page.locator(".activity-summary span")).to_have_count(2)
            help_choice = page.get_by_label("Kind of hint")
            help_choice.select_option("operation")
            current = page.locator('[aria-current="step"]').inner_text()
            submit_while_scrolled(page.get_by_role("button", name="Get a hint"))
            expect(help_choice).to_have_value("operation")
            expect(page.get_by_role("status")).to_contain_text("Preset hint (fallback)")
            expect(page.locator('[aria-current="step"]')).to_have_text(current)
            for output, operators in example_rows:
                conversion_answer(output, operators)
            expect(page.locator(".converted-expression")).to_have_text(example_rows[-1][0])
            page.get_by_text("Choose an example or enter your own").click()
            page.get_by_label("Custom expression", exact=True).fill("(-2+3")
            page.get_by_role("button", name="Use expression").click()
            expect(page.get_by_role("alert")).to_contain_text("Close every opening parenthesis")
            page.get_by_label("Custom expression", exact=True).fill("(-2+3)")
            page.get_by_role("button", name="Use expression").click()
            expect(page.get_by_text("Custom exercise", exact=True)).to_be_visible()
            for output, operators in custom_rows:
                conversion_answer(output, operators)
            expect(page.locator(".converted-expression")).to_have_text(custom_rows[-1][0])
            page.get_by_text("Choose an example or enter your own").click()
            page.get_by_label("Predefined expression").select_option("2")
            page.get_by_role("button", name="Use example").click()
            expect(page.get_by_text("Exercise 3 of 3", exact=True)).to_be_visible()
            fits()
        page.close()
        print(f"{width}px lesson passed")
    browser.close()
server.shutdown()
