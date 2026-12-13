"""Render saved offline and live results separately from the original benchmark."""

from xml.etree import ElementTree

from src.config import REPORT, read


def line(*fields):
    return (
        "| "
        + " | ".join(str(f).replace("|", "\\|").replace("\n", "<br>") for f in fields)
        + " |\n"
    )


def cells(r):
    return (
        "<br>".join(
            f"{c['file']} R{c['row']}C{c['column']} = {c['raw']}"
            for c in r["expected_cells"]
        )
        or "—"
    )


def tests():
    rows = read(REPORT / "browser17.json")["cases"]
    suite = ElementTree.parse(REPORT / "pytest.xml").find("testsuite")
    text = f"""# Chatbot test report

## AISHE repair · 14 December 2026

The original browser session mixed providers and retrieval modes. The supplied transcript records {sum(r["browser"] == "correct" for r in rows)}/17 correct and 11 false refusals. Replaying the same inputs on the old local Advanced path identified seven interpretation failures. In cases 4, 8, 9 and 16, that replay found the right ordered cells. The original model replies, mode settings and validator traces were unavailable for those browser turns. Their precise cause remains unresolved.

The revised local pipeline passed {sum(r["correct"] for r in rows)}/17. This control exercises interpretation, retrieval, selection, calculations, rendering and citation checks without network access. Coordinates below are one-based including the date column and header. The reference values come from reopening the CSVs. [Inputs](data/evaluation/browser17.json) · [Old local traces](reports/browser17_before.json) · [New answers and trace](reports/browser17.json)

| # | Question | Original browser | Old local stage | Expected cells in citation order | Revised local answer | Result |
|---|---|---|---|---|---|---|
"""
    for i, r in enumerate(rows, 1):
        stage = "Parser refused" if not r["old_parser"] else r["old_local"]
        if r["old_evidence"] and r["old_evidence"] == [c["id"] for c in r["cited"]]:
            stage += ", same evidence"
        text += line(
            i,
            r["question"],
            r["browser"],
            stage,
            cells(r),
            r["actual"],
            "PASS" if r["correct"] else "FAIL",
        )
    text += f"""
## Automated checks

[Pytest XML](reports/pytest.xml) records {suite.get("tests")} cases, {suite.get("failures")} failures, {suite.get("errors")} errors and {suite.get("skipped")} skips in {suite.get("time")} seconds. The suite includes the 17 cases above, real local retrieval and isolated uploads. Wrong year, geography, gender and category, adversarial input, missing operands, ties and simulated provider failures are exercised. Mocked provider tests are offline checks.

## Live Streamlit smoke test

The only hosted route exercised during this repair was Groq openai/gpt-oss-20b. Prior limits and the AppTest response matched the [published free plan](https://console.groq.com/docs/rate-limits). The response showed 999 requests and 7,297 tokens remaining before the two Chrome generations. The headers describe rate limits, not the account billing state. [Captured responses, headers and UI text](reports/streamlit_groq.json)

| Client | Case | Application output | Reference cells | Method | Tokens | Application | Model verification |
|---|---|---|---|---|---|---|---|
"""
    for r in read(REPORT / "streamlit_groq.json"):
        method = r.get("method") or r["trace"]["method"]
        i = r["case"]
        title = f"[{i or 'Fees'}](screenshots/review-{i}.png)" if "display" in r else i
        text += line(
            r["client"],
            title,
            r["actual"],
            cells(rows[i - 1]) if i else "—",
            method,
            r["tokens"] or "—",
            "PASS" if r["correct"] else "FAIL",
            {
                "Groq verified extraction": "PASS",
                "Deterministic recovery": "FAIL",
                "Local guard": "NOT RUN",
            }.get(method, "FAIL"),
        )
    return (
        text
        + """
Two of three hosted responses passed extraction verification. On case 17 the application rejected the model output and displayed a labeled deterministic recovery with both enrolment records and a Python difference. The model's rejected text was not logged. The unrelated tuition question stopped locally. A full hosted replay was outside the scope of the smoke test.

---

## Historical Groq sample before the repair

"""
    )


def metric(name, g):
    return line(
        name,
        f"{g['correct']}/{g['n']} ({g['correct'] / g['n']:.1%})",
        f"{g['false_refusals']}/{g['answerable']}" if g["answerable"] else "—",
        g["unsupported_answers"],
        f"{g['accurate_citations']}/{g['cited_answers']}"
        if g["cited_answers"]
        else "—",
    )


def evaluation():
    text = """# Evaluation report

## AISHE generalization review · 14 December 2026

These offline runs use Advanced retrieval and Local extractive. The [17 supplied regressions](TEST_REPORT.md) and development cases were kept separate from three new sets of questions. Each set was written after recording hashes of the application, source and seven CSVs. After inspecting failures on the first two sets, those questions became regressions. Only the third first pass measures fresh wording on the final revision. Each set covers all seven sources. No independent human panel reviewed the questions.

[Reference checker](src/evaluation/raw_review.py) reads CSV series and dates directly, independent of the production parser and index. It checks the expected disposition, exact refusals, source coordinates in order, visible values, scope, units and Decimal calculations. A false refusal is a refusal on an answerable input. Unsupported answers include a factual output where clarification was needed or a factual output failing the reference check. Citation accuracy counts entire ordered evidence sets among answers with citations. A dash means there was no denominator. Rankings include tied results. The hosted smoke test is reported separately in the [test report](TEST_REPORT.md).
"""
    for i, suffix in enumerate(("", "_final", "_confirm"), 1):
        name = "holdout" + suffix
        data = read(REPORT / (name + ".json"))
        text += f"""
### First pass {i}

[Questions and reference series](data/evaluation/{name}.json) · [Application hashes](reports/review{suffix}_freeze.json) · [Case results](reports/{name}.json)

| Category | Correct | False refusals / answerable | Unsupported answers | Accurate / cited |
|---|---|---|---|---|
"""
        for k, g in data["groups"].items():
            text += metric(k, g)
        text += metric("Total", data["total"])
        if i < 3:
            replay = read(REPORT / (name + "_replay.json"))
            text += "\n| First-pass miss | Expected action | Observed answer | Regression replay |\n|---|---|---|---|\n"
            for r, after in zip(data["cases"], replay["cases"], strict=True):
                assert r["question"] == after["question"]
                if not r["correct"]:
                    text += line(
                        r["question"],
                        r["expected"],
                        r["actual"],
                        "PASS" if after["correct"] else "FAIL",
                    )
            note = (
                "Changes covered contractions, geographic names with ampersands and verb forms."
                if i == 1
                else "Changes included unspecified subgroup clarification, plurals and common question framing. Previously, an ambiguous social category request incorrectly received the overall Bihar total."
            )
            g = replay["total"]
            text += f"\n{note} [Regression replay](reports/{name}_replay.json) scored {g['correct']}/{g['n']} after changes.\n"
    return (
        text
        + """
These samples are small, especially for arithmetic and tied rankings. They test specific supported interpretations. Unknown language and unsupported intersections can still lead to refusals. The historical retrieval experiment below used a different evidence gate. Its scores and the dashboard snapshots predate exact catalog selection.

---

## Historical 100-question benchmark and hosted comparison

"""
    )
