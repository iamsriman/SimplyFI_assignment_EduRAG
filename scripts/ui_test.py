"""Real browser smoke test. Runs against localhost and saves genuine Chromium screenshots."""

import sys

from playwright.sync_api import sync_playwright

from src.config import REFUSE, REPORT, ROOT, STORE, read, save, timestamp


def run(live):
    folder = ROOT / "screenshots"
    folder.mkdir(exist_ok=True)
    resume = "--resume-manager" in sys.argv
    log = read(REPORT / "ui.json")[:8] if resume else []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(45000)
        page.goto("http://127.0.0.1:8501")

        def wait(text):
            page.get_by_text(text, exact=False).first.wait_for(state="visible")
            page.wait_for_timeout(650)

        def snap(name):
            assert page.locator('[data-testid="stException"]').count() == 0
            page.screenshot(path=folder / (name + ".png"), full_page=True)
            print(name, flush=True)
            log.append(dict(view=name, status="PASS", time=timestamp()))
            save(REPORT / "ui.json", log)

        def nav(name):
            page.get_by_text(name, exact=True).first.click()
            page.wait_for_timeout(750)

        def select(n, text):
            page.locator('[data-testid="stSelectbox"]').nth(n).click()
            page.get_by_role("option", name=text, exact=True).click()
            page.wait_for_timeout(650)

        def ask(q, expected):
            box = page.locator("textarea").first
            box.fill(q)
            box.press("Enter")
            wait(expected)

        def clear():
            page.get_by_role("button", name="Clear chat").click()
            wait("Try a question")

        try:
            wait("Try a question")
            if not resume:
                snap("01-chat")
                if not live:
                    select(1, "Local extractive")
                ask("How many colleges were in Kerala in 2021-22?", "1463 colleges")
                snap("02-factual")
                page.get_by_text("Cited source", exact=False).first.click()
                wait("Measure of India")
                snap("03-evidence")
                clear()
                ask("What college count did Kerala record in 2021-22?", "1463 colleges")
                snap("04-paraphrase")
                clear()
                ask("Who won the World Cup?", REFUSE)
                snap("05-refusal")
                clear()
                page.locator('[data-testid="stSelectbox"]').nth(1).click()
                page.wait_for_timeout(450)
                snap("06-provider")
                page.keyboard.press("Escape")
                nav("Dataset Manager")
                wait("Upload a dataset")
                snap("07-datasets")
                uploader = page.locator("input[type=file]").first
                uploader.set_input_files(
                    dict(name="invalid.csv", mimeType="text/csv", buffer=b"wrong")
                )
                wait("Invalid input")
                snap("08-invalid")
            nav("AI Chat")
            wait("Try a question")
            nav("Dataset Manager")
            wait("Upload a dataset")
            uploader = page.locator("input[type=file]").first
            uploader.set_input_files(
                dict(
                    name="example.json",
                    mimeType="application/json",
                    buffer=b'[{"question":"Which room?","answer":"Room 42"}]',
                )
            )
            wait("Record type")
            nav("Q&A")
            wait("Answer column")
            snap("09-upload")
            existing = set(STORE.glob("upload-*/manifest.json"))
            page.get_by_role("button", name="Build private index").click()
            page.wait_for_timeout(3500)
            (created,) = set(STORE.glob("upload-*/manifest.json")) - existing
            assert list(read(created)["config"]["files"]) == ["example.json"]
            page.locator('[data-testid="stSelectbox"]').first.click()
            option = page.get_by_role("option", name=created.parent.name, exact=True)
            option.wait_for()
            private = option.inner_text()
            option.click()
            wait("Permanently delete")
            if live or resume:
                select(1, "Local extractive")
            nav("AI Chat")
            wait("Search your records")
            ask("Which room?", "Room 42")
            snap("10-isolation")
            nav("Dataset Manager")
            wait("Permanently delete")
            page.get_by_text("Permanently delete " + private).first.click()
            page.get_by_role("button", name="Delete upload").click()
            wait("Measure of India")
            nav("Ingestion Monitor")
            wait("vectors")
            snap("11-ingestion")
            nav("Evaluation Dashboard")
            wait("Export CSV")
            snap("12-evaluation")
            nav("Settings")
            wait("Save settings")
            page.get_by_role("button", name="Save settings").click()
            wait("Settings saved")
            snap("13-settings")
        except Exception:
            page.screenshot(path=ROOT / ".cache/ui-debug.png", full_page=True)
            print(page.locator("body").inner_text()[:1300])
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run("--live" in sys.argv)
