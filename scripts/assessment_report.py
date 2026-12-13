"""Add the new acceptance evidence without overwriting the prior studies."""

from scripts.review_report import cells, line, metric
from src.config import REPORT, read


def report(name):
    return read(REPORT / (name + ".json"))


def tests():
    startup = report("cloud_startup")
    text = f"""# SimplyFI acceptance tests

## Startup and comparison changes

An isolated Streamlit AppTest on Windows used the existing interpreter with a fresh project copy, no credentials, no Chroma storage and no model files. It downloaded both pinned snapshots. Initial startup and verification took {startup["cold_seconds"]} seconds and published {startup["vectors"]:,} vectors. Two reruns reused the generation. Local chat returned “{startup["answer"]}” The public Linux site was not accessed. A concurrent test run hit a PyTorch allocation failure (110/111). After reducing the reranker batch from 16 to 4 and testing separately, Pytest passed 111/111 in 66.72 seconds. The browser timed out on the third case while waiting for an answer. The last two checks resumed in a new server process. The first two use exhaustive comparisons and bypass reranking. [Cold startup](reports/cloud_startup.json) · [Startup test](scripts/test_startup.py)

The original parser found both locations, GER and the survey year, then declined at its residual vocabulary check on line 416. The remaining unknown words were “above”, “both” and “rates”, plus the list number on the numbered input. Neither invocation made a model call. The simpler wording retrieved both records. A first restricted network attempt produced a provider error. On a network-enabled Streamlit retry Groq returned a response that failed extraction validation. The old app recovered using both source cells. [Local trace](reports/comparison_before.json) · [Original Streamlit trace](reports/comparison_before_ui.json)

## Final Chrome test, Advanced retrieval and Groq openai/gpt-oss-20b

The pre-repair successful HTTP response showed 999 requests and 7,245 tokens remaining. Chrome used the same configured route. The local guard requires no tokens. A verified extraction means the model returned the required source data and the application formatted the answer and computed any differences. A recovery counts as a failed model check.

| Question | Expected from CSV or policy | Actual | Grounded | Method | Model | Tokens |
|---|---|---|---|---|---|---|
"""
    for i, (r, c) in enumerate(
        zip(report("assessment_ui"), report("comparatives")["cases"], strict=True), 1
    ):
        method = r["method"]
        text += line(
            r["question"],
            (cells(c) + " " + c["expected_calculation"])
            if c["expected_cells"]
            else c["actual"],
            r["actual"],
            "PASS" if r["correct"] else "FAIL",
            f"[{method}](screenshots/assessment-{i}.png)",
            "PASS"
            if method == "Groq verified extraction"
            else "NOT RUN"
            if method == "Local guard"
            else "FAIL",
            r["tokens"] or "—",
        )
    text += """
[Live browser evidence](reports/assessment_ui.json) · [Verified local controls](reports/comparatives.json)

## Fresh offline chatbot cases

Expected coordinates are one-based. Expected values and operations were checked against the original raw series, including exact survey years, dimensions, units and the entire ordered citation list. This set was written after the final source freeze.

| Question | Expected | Actual | Grounded |
|---|---|---|---|
"""
    for c in report("holdout_direction")["cases"]:
        text += line(
            c["question"],
            (cells(c) + " " + c["expected_calculation"])
            if c["expected_cells"]
            else c["expected"],
            c["actual"],
            "PASS" if c["correct"] else "FAIL",
        )
    return text + "\n## Original regression suite and earlier provider studies\n\n"


def evaluation():
    text = """# Assessment evaluation

All new offline cases ran through the application using Local extractive. The first 21-case set caught two relative-percentage errors despite correct citations. The parser had treated “what percent higher” and “what percent lower” as absolute gaps when the subject separated the adjective from “than”. Both displayed 20.08 percentage points. The reference answers were 126.45% above and 55.84% below respectively. After repair that set became a regression. The next 12 cases were independently specified using fresh wording after a new code freeze. Both sets cover all seven sources. The subsequent reranker batch reduction affects execution memory. The saved hashes describe the application as tested at each first pass. The suites were authored and checked programmatically without external human adjudication.

[First code hashes](reports/cloud_freeze.json) · [Final code hashes](reports/direction_freeze.json) · [Live results](TEST_REPORT.md)

| Run or category | Correct | False refusals / answerable | Unsupported answers | Accurate / cited |
|---|---|---|---|---|
"""
    for name in (
        "holdout_cloud",
        "holdout_cloud_replay",
        "holdout_direction",
        "browser17",
        "holdout_replay",
        "holdout_final_replay",
        "holdout_confirm_replay",
    ):
        data = report(name)
        text += metric(f"[{name}](reports/{name}.json)", data["total"])
        if name in ("holdout_direction", "holdout_cloud"):
            for k, v in data["groups"].items():
                text += metric("↳ " + k, v)
    return text + "\n## Earlier evaluation history\n\n"
