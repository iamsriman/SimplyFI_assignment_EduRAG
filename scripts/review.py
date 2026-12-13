"""Offline application evaluation with an independent CSV oracle."""

import sys

from src.config import REPORT, ROOT, digest, read, save, timestamp
from src.evaluation.raw_review import assess, summarize
from src.rag_pipeline import LOCAL, ask
from src.retrieval.search import Search


def run(search, suite):
    path = ROOT / "data/evaluation" / f"{suite}.json"
    cases = read(path)
    baseline = read(REPORT / "browser17_before.json") if suite == "browser17" else []
    rows = []
    for i, case in enumerate(cases):
        out = ask(search, case["question"], LOCAL)
        row = assess(case, out)
        if baseline:
            prior = baseline[i]
            assert prior["question"] == case["question"]
            row.update(
                browser=case["browser"],
                old_parser="filters" in prior,
                old_local=prior["status"],
                old_evidence=[r["id"] for r in prior["citations"]],
            )
        rows.append(row)
        if not row["correct"]:
            print("FAIL", case["question"], row["actual"][:240])
    report = dict(
        timestamp=timestamp(),
        questions_sha256=digest(path.read_bytes()),
        provider=LOCAL,
        total=summarize(rows),
        groups={
            s: summarize([r for r in rows if r["category"] == s])
            for s in sorted({r["category"] for r in rows})
        },
        cases=rows,
    )
    dest = REPORT / (suite + ".json")
    if suite.startswith("holdout") and dest.exists():
        dest = REPORT / (suite + "_replay.json")
    save(dest, report)
    print(suite, report["total"], report["groups"], flush=True)


if __name__ == "__main__":
    search = Search()
    for suite in sys.argv[1:] or ["browser17"]:
        if suite not in (
            "holdout_direction",
            "browser17",
            "holdout",
            "holdout_final",
            "holdout_confirm",
            "holdout_cloud",
            "comparatives",
        ):
            raise ValueError("Unknown suite")
        run(search, suite)
