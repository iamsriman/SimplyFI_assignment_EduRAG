"""Explicit live smoke test, limited to the public AISHE questions selected below."""

import re
import sys
import time

from src.config import REFUSE, REPORT, ROOT, read, save, timestamp
from src.evaluation.raw_review import assess
from src.generation.providers import configured, setting

CASES = read(ROOT / "data/evaluation/browser17.json")
LOG = REPORT / "streamlit_groq.json"
MODEL = configured("Groq")


def budget(limits):
    return (
        limits.get("x-ratelimit-limit-requests") == "1000"
        and limits.get("x-ratelimit-limit-tokens") == "8000"
        and int(limits.get("x-ratelimit-remaining-requests", "0")) >= 5
        and int(limits.get("x-ratelimit-remaining-tokens", "0")) >= 4000
    )


def preflight():
    from streamlit.testing.v1 import AppTest

    probes = [
        r
        for r in read(REPORT / "probes.json")
        if r.get("model") == MODEL and r.get("limits")
    ]
    assert MODEL == "openai/gpt-oss-20b" and budget(probes[-1]["limits"])
    assert setting("DEFAULT_PROVIDER", "Groq").lower() == "groq"
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
    assert not at.exception and at.session_state["provider"] == "Groq"
    at.chat_input[0].set_value(CASES[3]["question"]).run()
    assert not at.exception
    out = at.session_state["history"]["aishe"][-1]
    check = assess(CASES[3], out)
    check.update(
        case=4,
        client="Streamlit AppTest",
        tokens=out.get("tokens"),
        limits=out.get("limits", {}),
        timestamp=timestamp(),
    )
    save(LOG, [check])
    print(check)
    assert check["correct"] and out.get("model") == MODEL and budget(check["limits"])


def chrome(port):
    from playwright.sync_api import sync_playwright

    log = read(LOG)
    assert len(log) == 1 and budget(log[-1]["limits"])
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1080})
        page.set_default_timeout(120000)
        page.goto(f"http://127.0.0.1:{int(port)}")
        page.get_by_text("Try a question").wait_for()
        assert "Groq" in page.locator('[data-testid="stSelectbox"]').nth(1).inner_text()
        for case_no in (15, 17, 0):
            question = (
                CASES[case_no - 1]["question"]
                if case_no
                else "What was the tuition fee at Delhi universities in 2019-20?"
            )
            box = page.locator("textarea").first
            box.fill(question)
            box.press("Enter")
            bot = page.locator('[data-testid="stChatMessage"]').nth(1)
            bot.wait_for()
            page.wait_for_timeout(700)
            observed = bot.inner_text()
            answer = (
                bot.locator('[data-testid="stText"]').first.inner_text()
                if bot.locator('[data-testid="stText"]').count()
                else ""
            )
            sources = []
            for button in bot.get_by_text("Cited source", exact=False).all():
                button.click()
                page.wait_for_timeout(200)
                sources.append(button.inner_text())
            details = bot.inner_text()
            expected = (
                read(REPORT / "browser17.json")["cases"][case_no - 1]
                if case_no
                else None
            )
            checks = (
                bool(answer == REFUSE and not sources)
                if not expected
                else (
                    " ".join(answer.split()) == " ".join(expected["actual"].split())
                    and len(sources) == len(expected["cited"])
                    and all(
                        c["file"] in details
                        and c["id"] in details
                        and c["label"] in details
                        and c["raw"] in details
                        for c in expected["cited"]
                    )
                )
            )
            method = (
                "Groq verified extraction"
                if "Groq verified extraction" in observed
                else (
                    "Deterministic recovery"
                    if "Deterministic recovery" in observed
                    else "Local guard"
                    if not expected
                    else "Error"
                )
            )
            tokens = re.search(r"(\d+) tokens", observed)
            record = dict(
                timestamp=timestamp(),
                case=case_no,
                client="Chrome + Streamlit",
                question=question,
                actual=answer,
                method=method,
                correct=checks,
                sources=sources,
                model=MODEL if MODEL in observed else None,
                tokens=int(tokens[1]) if tokens else None,
                display=details,
            )
            log.append(record)
            save(LOG, log)
            print(case_no, method, checks, answer, flush=True)
            page.screenshot(
                path=ROOT / "screenshots" / f"review-{case_no}.png", full_page=True
            )
            if expected and not tokens:
                break
            page.get_by_role("button", name="Clear chat").click()
            page.get_by_text("Try a question").wait_for()
            time.sleep(5)
        browser.close()
    assert len(log) == 4 and all(x["correct"] for x in log)


if __name__ == "__main__":
    if sys.argv[1:] == ["--preflight"]:
        preflight()
    elif len(sys.argv) == 3 and sys.argv[1] == "--browser":
        chrome(sys.argv[2])
    else:
        raise SystemExit(
            "Use --preflight first and then --browser PORT. Check free quota before both."
        )
