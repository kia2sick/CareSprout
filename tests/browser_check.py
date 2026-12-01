"""Optional real-browser checks; install requirements-test.txt first."""
import secrets
import sys
import tempfile
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import create_app


def check_width(page, width):
    page.set_viewport_size({"width": width, "height": 900})
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), f"Overflow: {page.url} at {width}px"


def run():
    with tempfile.TemporaryDirectory() as folder:
        app = create_app({"TESTING": True, "SECRET_KEY": secrets.token_hex(32), "DATA_FILE": str(Path(folder) / "data.json")})
        server = make_server("127.0.0.1", 0, app)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        origin = f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(channel="chrome", headless=True)
                context = browser.new_context(viewport={"width": 1366, "height": 900})
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(origin)
                for width in (1366, 375, 320):
                    check_width(page, width)
                page.goto(origin + "/account")
                for width in (1366, 375, 320):
                    check_width(page, width)
                page.locator("#register-name").fill("Alex Browser Example")
                page.locator("#register-email").fill("browser@example.com")
                page.locator("#register-password").fill("fictional-password")
                page.locator("#register-confirm").fill("different-password")
                page.get_by_role("button", name="Create account", exact=True).click()
                assert page.locator("#register-form .feedback").inner_text() == "The passwords do not match."
                assert page.locator("#register-confirm").evaluate("element => element === document.activeElement")
                page.locator("#register-confirm").fill("fictional-password")
                page.get_by_role("button", name="Create account", exact=True).click()
                page.wait_for_url(origin + "/patient")
                page.get_by_role("button", name="Show guidance").click()
                assert page.locator("#dashboard-help-panel").is_visible()
                page.get_by_role("button", name="Hide guidance").click()
                assert not page.locator("#dashboard-help-panel").is_visible()
                page.get_by_role("link", name="Record an appointment", exact=True).click()
                page.locator("#appointment-doctor").fill("Dr. Browser Example")
                page.locator("#appointment-date").fill("2099-12-12")
                page.locator("#appointment-time").fill("10:30")
                page.locator("#appointment-location").fill("Fictional clinic")
                page.get_by_role("button", name="Save tracker entry").click()
                page.wait_for_url("**/appointments/*")
                visit_url = page.url
                page.locator("#task-text").fill("<b>Check the location</b>")
                page.get_by_role("button", name="Add task", exact=True).click()
                assert page.locator(".task-item p").inner_text() == "<b>Check the location</b>"
                assert page.locator(".task-item b").count() == 0
                page.get_by_role("button", name="Mark complete", exact=True).click()
                page.locator("#task-filter").select_option("unfinished")
                assert not page.locator(".task-item").is_visible()
                page.locator("#task-filter").select_option("all")
                page.locator("#visit-notes").fill("Fictional browser takeaway")
                page.locator("#visit-follow-up").fill("Check my question list")
                page.get_by_role("button", name="Save personal notes").click()
                page.reload()
                assert page.locator("#visit-notes").input_value() == "Fictional browser takeaway"
                for width in (1366, 375, 320):
                    check_width(page, width)
                page.get_by_role("link", name="My care space", exact=True).first.click()
                page.locator("#appointment-filter").select_option("past")
                assert not page.locator(".appointment-card").is_visible()
                page.locator("#appointment-filter").select_option("upcoming")
                assert page.locator(".appointment-card").is_visible()
                page.locator("#question-text").fill("Where is the clinic?")
                page.get_by_role("button", name="Add question", exact=True).click()
                page.get_by_role("link", name="Edit", exact=True).click()
                page.locator("#question-text").fill("Which room should I go to?")
                page.get_by_role("button", name="Save changes", exact=True).click()
                page.get_by_role("button", name="Mark answered", exact=True).click()
                assert page.locator(".completed-text").inner_text() == "Which room should I go to?"
                for width in (1366, 375, 320):
                    check_width(page, width)
                output = Path(__file__).resolve().parents[1] / "test_artifacts"
                output.mkdir(exist_ok=True)
                page.screenshot(path=str(output / "patient-phone.png"), full_page=True)
                check_width(page, 1366)
                page.screenshot(path=str(output / "patient-desktop.png"), full_page=True)
                page.goto(visit_url)
                page.get_by_role("button", name="Mark cancelled", exact=True).click()
                assert "Marked cancelled" in page.locator(".pill").inner_text()
                page.get_by_role("button", name="Undo cancellation mark", exact=True).click()
                page.get_by_role("button", name="Log out", exact=True).click()
                page.goto(visit_url)
                page.wait_for_url(origin + "/account")
                assert not errors, errors
                context.close()

                # Normal POST forms must work without JavaScript as well.
                no_js = browser.new_context(java_script_enabled=False)
                page = no_js.new_page()
                page.goto(origin + "/account")
                page.locator("#login-email").fill("browser@example.com")
                page.locator("#login-password").fill("fictional-password")
                page.get_by_role("button", name="Log in", exact=True).click()
                page.wait_for_url(origin + "/patient")
                assert page.get_by_text("Dr. Browser Example", exact=True).is_visible()
                no_js.close()
                browser.close()
                print("PASS: browser workflow, JS validation, help, filters, persistence, logout, no-JS login, no JS errors, layouts at 320/375/1366px")
        finally:
            server.shutdown()
            thread.join(timeout=5)
            server.server_close()


if __name__ == "__main__":
    run()
