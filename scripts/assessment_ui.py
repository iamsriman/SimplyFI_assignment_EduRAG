"""Bounded, explicitly requested browser check. Requires fresh quota evidence."""

import re
import sys
import time

from playwright.sync_api import sync_playwright

from scripts.smoke_groq import MODEL, budget
from src.config import REPORT, ROOT, read, save, timestamp


def run(port, resume=False):
    probe = read(REPORT / "comparison_before_ui.json")[-1]
    assert probe["model"] == MODEL == "openai/gpt-oss-20b" and budget(probe["limits"])
    cases = read(REPORT / "comparatives.json")["cases"]
    log = read(REPORT / "assessment_ui.json") if resume else []
    assert all(
        r["correct"] and r["question"] == cases[i]["question"]
        for i, r in enumerate(log)
    )
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1150})
        page.set_default_timeout(120000)
        page.goto(f"http://127.0.0.1:{int(port)}")
        page.get_by_text("Try a question").wait_for()
        dropdown = page.locator('[data-testid="stSelectbox"]')
        assert (
            "Advanced" in dropdown.nth(2).inner_text()
            and "Groq" in dropdown.nth(1).inner_text()
        )
        assert MODEL in page.locator("body").inner_text()
        page.screenshot(path=ROOT / "screenshots/assessment-home.png", full_page=True)
        for i, case in enumerate(cases[len(log) :], len(log) + 1):
            assert case["correct"]
            box = page.locator("textarea").first
            box.fill(case["question"])
            box.press("Enter")
            bot = page.locator('[data-testid="stChatMessage"]').nth(1)
            try:
                bot.wait_for()
            except Exception:
                page.screenshot(
                    path=ROOT / "screenshots/assessment-trouble.png", full_page=True
                )
                raise
            page.wait_for_timeout(950)
            text = bot.inner_text()
            for item in bot.get_by_text("Cited source", exact=False).all():
                item.click()
                page.wait_for_timeout(250)
            details = bot.inner_text()
            answer = (
                bot.locator('[data-testid="stText"]').first.inner_text()
                if bot.locator('[data-testid="stText"]').count()
                else ""
            )
            tokens = re.search(r"(\d+) tokens", text)
            route = next(
                (
                    v
                    for v in ("Groq verified extraction", "Deterministic recovery")
                    if v in text
                ),
                "Local guard" if not case["cited"] and MODEL not in text else "Error",
            )
            ok = (
                answer.split() == case["actual"].split()
                and details.count("Cited source") == len(case["cited"])
                and all(
                    all(str(c[k]) in details for k in ("id", "label", "raw", "file"))
                    for c in case["cited"]
                )
            )
            log.append(
                dict(
                    timestamp=timestamp(),
                    question=case["question"],
                    actual=answer,
                    method=route,
                    model=MODEL if MODEL in text else None,
                    tokens=int(tokens[1]) if tokens else None,
                    correct=ok,
                    display=details,
                )
            )
            save(REPORT / "assessment_ui.json", log)
            print(i, route, ok, answer, flush=True)
            page.screenshot(
                path=ROOT / f"screenshots/assessment-{i}.png", full_page=True
            )
            if case["cited"] and not tokens:
                break
            page.get_by_role("button", name="Clear chat").click()
            page.get_by_text("Try a question").wait_for()
            time.sleep(4)
        browser.close()
        assert len(log) == 4 and all(r["correct"] for r in log)


if __name__ == "__main__":
    run(sys.argv[1], "--resume" in sys.argv)
