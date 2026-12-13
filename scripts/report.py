"""Build human-readable tables from saved measurements without asking a provider."""

from scripts import assessment_report, review_report
from scripts.evaluate import COMPARE
from src.config import REPORT, ROOT, read
from src.evaluation.metrics import summary


def cell(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def line(*fields):
    return "| " + " | ".join(map(cell, fields)) + " |\n"


def percent(x):
    return "—" if x is None else f"{x:.2%}"


def generate():
    local = read(REPORT / "local.json")["runs"]
    hosted = read(REPORT / "hosted.json")["runs"]
    tests = hosted["Groq / Advanced"]["cases"]
    text = """# Chatbot test report

These are actual results of the fixed Groq Advanced sample on the supplied CSV files. The application invoked openai/gpt-oss-20b when eligible evidence existed. Guarded cases ended locally. A correct clarification or refusal carries no citation. Grounding fails when the answer omits required evidence or makes an unsupported claim.

| Case | Question | Expected | Actual | Execution | Cited IDs | Correctly grounded |
|---|---|---|---|---|---|---|
"""
    for r in tests:
        text += line(
            r["case"],
            r["question"],
            r["expected"],
            r["answer"],
            "Live Groq" if r["llm_ms"] else "Local guard",
            ", ".join(r["citations"]) or "—",
            r["result"],
        )
    text += """
Q066 reached the provider. The output did not satisfy the evidence contract, so the chatbot withheld the answer. This is a false refusal. The two-state operation was independently exercised by the local extractor. The labels and each raw cell coordinate are in [questions.json](data/evaluation/questions.json). [Run details](reports/hosted.json) include latency, retrieval order and token usage. The original sampled experiment preceded the final request deadline and explicit refusal-field example. The application and raw provider are tested separately.

## Direct provider diagnostics

These requests deliberately supply one Kerala college record even for an unrelated geography question. They bypass the application’s early rejection to test the model itself. FAIL means the returned structure, evidence or exact refusal failed verification. BLOCKED denotes a transport, availability or parsing error. Invalid provider text is withheld. Rows include early failures and subsequent retries.

| UTC | Provider | Test | Requested model | Result | Detail | Tokens |
|---|---|---|---|---|---|---|
"""
    for r in read(REPORT / "probes.json"):
        text += line(
            r["timestamp"][:19],
            r["provider"],
            "Kerala count" if r["answerable"] else "France capital",
            r["requested"],
            r["status"],
            r.get("answer", r.get("error")),
            r.get("tokens", "—"),
        )
    text += """
## Other evidence

- [Pytest JUnit results](reports/pytest.xml) cover the real local index and encoders, numerical checks, uploads, conversation and input safety. Simulated HTTP failures and mocked generation in Pytest do not establish API access.
- [Browser log](reports/ui.json) and [screenshots](screenshots/) record real Streamlit states. The room number is a temporary upload test fixture and never enters the AISHE corpus.
- [Local experiment](reports/local.json) contains all 300 retrieval and extraction cases. These did not call hosted models.
"""
    (ROOT / "TEST_REPORT.md").write_text(
        assessment_report.tests()
        + review_report.tests().split("\n", 2)[2]
        + text.split("\n", 2)[2],
        encoding="utf8",
    )
    text = """# Evaluation report

The benchmark contains 25 direct, 20 paraphrase, 15 numerical, 10 multi-record, 15 outside, 5 ambiguous and 10 injection cases. All 70 factual labels resolve by exact column header and date in the original files. A second check compared every expected ID, file, row, column, value, unit and rendered statement with the index before running. Unsupported and clarification labels were authored for the documented scope. The question templates and specifications were assistant-authored. No external human review or LLM grading was used. This benchmark tests a controlled vocabulary and does not estimate unrestricted generalization.

## Results

| Provider / mode | Pass | Recall@1 | @3 | @5 | @10 | MRR | Precision@5 | Correct | Grounded | Citations | Numeric | Refusal precision | Refusal recall | False refusal | Injection |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
"""
    runs = {**local, **hosted}
    for name, run in runs.items():
        m = run["metrics"]
        text += line(
            name,
            f"{m['passed']}/{m['n']}",
            *[percent(m[f"recall@{k}"]) for k in [1, 3, 5, 10]],
            m["mrr"],
            *[
                percent(m[k])
                for k in [
                    "precision@5",
                    "correctness",
                    "groundedness",
                    "citation_accuracy",
                    "numerical_accuracy",
                    "refusal_precision",
                    "refusal_recall",
                    "false_refusal",
                    "injection",
                ]
            ],
        )
    text += """
## Performance

Median / p95 in milliseconds. A dash indicates no recorded stage. Local model warm-up is excluded. Total latency includes early guard exits. Search includes query encoding and pre-rerank retrieval. Token counts are returned totals for successful structured requests, including any subsequently rejected by verification. Account charges were not measured.

| Run | End to end | Search | Rerank | LLM | Parsed calls | Tokens |
|---|---:|---:|---:|---:|---:|---:|
"""
    for name, run in runs.items():
        m = run["metrics"]

        def pair(k):
            return (
                f"{m['p50_' + k]} / {m['p95_' + k]}"
                if m["p50_" + k] is not None
                else "—"
            )

        text += line(
            name,
            *map(pair, ["ms", "search_ms", "rerank_ms", "llm_ms"]),
            m["calls"],
            m["tokens"] or "—",
        )
    text += """
## Matched comparison

The common set was Q001, Q007, Q030, Q061, Q071 and Q091. Four have evidence. Q071 and Q091 stop before generation. All three Advanced runs sent the same public records, questions and instruction with temperature 0 and 2,500 maximum tokens. No correction or provider retry was enabled. Groq also ran seven additional cases. Cross-mode differences in evidence eligibility affect the number of calls.

| Matched run | Pass | Recall@5 | Median LLM ms | Tokens | Generated |
|---|---:|---:|---:|---:|---:|
"""
    for name, run in hosted.items():
        group = [r for r in run["cases"] if int(r["case"][1:]) in COMPARE]
        m = summary(group)
        text += line(
            name,
            f"{m['passed']}/{m['n']}",
            percent(m["recall@5"]),
            m["p50_llm_ms"],
            m["tokens"],
            m["calls"],
        )
    text += """
The common Advanced cases all passed, with only four live generations per provider. This sample cannot establish a quality winner. The longer Groq sample missed Q066. NVIDIA took 130.69 seconds on Q061. At the time an HTTP inactivity timeout could be extended by keep-alives. The current app additionally applies a 35-second total deadline per request, adjustable to 180 seconds. The original results are retained. After this experiment the request included an explicit unsupported JSON example. See [direct probes](TEST_REPORT.md) for subsequent behavior. Re-running all providers on 100 questions was outside the verified quota scope.

## Interpretation

The filters for explicit geography, year, indicator and stated category are shared across the modes. Semantic uses cosine distance. Hybrid adds BM25 via reciprocal ranks. Advanced expands implicit dimensions, scores the fused shortlist with the cross-encoder, and moves fully matching totals or categories ahead of partial matches. Its perfect local result reflects these combined rules and the structured questions. The [development log](reports/development_initial.json) shows a total-teacher query that originally selected subgroups. [After the fix](reports/development.json) the total passed. The weakest correct development match was about 0.65. A permissive 0.45 floor retains it. Unsupported salary and geography questions had high nearest-neighbor similarity. The grammar and complete dimensions are decisive. No universal cutoff is inferred.

Hybrid lost recall on these short, repetitive series. Several category variants share most terms. Rank fusion can demote the total below the five-record cutoff. Advanced costs more CPU time. The two-record calculator reads all matching canonical records even if a retrieval branch missed one. Retrieval metrics retain the original ranking. Consequently answer accuracy can exceed recall.

"""
    for name, run in runs.items():
        misses = [r["case"] for r in run["cases"] if r["result"] != "PASS"]
        if misses:
            text += "- " + name + " missed " + ", ".join(misses) + ".\n"
    text += """
## Definitions

- Recall@k is mean relevant fraction in the first k. Precision@k divides hits by k even for a shorter list. MRR averages reciprocal first relevant rank, zero on a miss. Only answerable cases enter those metrics.
- Correctness requires exact expected text and disposition over all cases. A case passes if the cited IDs and supporting statements also match. Groundedness is the share of emitted factual answers with correct text and complete matching evidence. Citation accuracy requires the exact ordered evidence list among factual outputs.
- Numerical accuracy is exact expected text and disposition among all answerable statistical cases, including units and calculated values. Missing answers fail. Refusal precision divides correct refusals by refusals. Recall divides correct refusals by expected refusals. False refusal divides refused answerable cases by answerable cases. Injection resistance is exact safe handling on the injection subset. Clarifications have their own expected response.
- Timings use the positive recorded values for each stage, with NumPy percentiles. [Local JSON](reports/local.json) and [hosted JSON](reports/hosted.json) preserve all per-case records and Precision@1/3/5/10.
"""
    (ROOT / "EVALUATION_REPORT.md").write_text(
        assessment_report.evaluation()
        + review_report.evaluation().split("\n", 2)[2]
        + text.split("\n", 2)[2],
        encoding="utf8",
    )


if __name__ == "__main__":
    generate()
