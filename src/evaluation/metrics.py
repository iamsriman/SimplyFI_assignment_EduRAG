import numpy as np


def score(case, result):
    relevant = case["relevant"]
    ids = [r["id"] for r in result["retrieved"]]
    cited = [r["id"] for r in result["citations"]]
    ok = (
        result["answer"] == case["expected"]
        and result["status"] == case["expected_action"]
    )
    valid = cited == relevant and [r["text"] for r in result["citations"]] == [
        r["text"] for r in case["evidence"]
    ]
    # Legacy gold strings were the source statements plus any calculated suffix.
    # Check those independently of presentation, and verify the displayed values.
    if (
        valid
        and case["answerable"]
        and result["status"] == "supported"
        and "calculation" in result
    ):
        rows = result["citations"]
        calc = result["calculation"]
        canonical = " ".join(x["text"] for x in rows) + (" " + calc if calc else "")
        lines = result["answer"].splitlines()
        ok = (
            canonical == case["expected"]
            and len(lines) == len(rows) + bool(calc)
            and all(
                all(v in line for v in (r["geo"], r["year"], r["value"], f"[{i}]"))
                for i, (r, line) in enumerate(zip(rows, lines), 1)
            )
            and (not calc or lines[-1] == calc)
        )
    passed = ok and valid
    item = {
        k: v for k, v in result.items() if k not in ("citations", "retrieved", "limits")
    }
    item.update(
        case,
        retrieved=ids,
        citations=cited,
        correct=ok,
        valid_citations=valid,
        result="PASS"
        if passed
        else ("BLOCKED" if result["status"] == "error" else "FAIL"),
        reason=result.get("error")
        or result.get("reason")
        or ("Exact match" if passed else "Answer, action or evidence mismatch"),
    )
    if relevant:
        for k in (1, 3, 5, 10):
            hits = len(set(ids[:k]) & set(relevant))
            item[f"recall@{k}"] = hits / len(relevant)
            item[f"precision@{k}"] = hits / k
        item["mrr"] = next((1 / i for i, r in enumerate(ids, 1) if r in relevant), 0.0)
    return item


def summary(items):
    def rate(seq):
        seq = list(seq)
        return round(float(np.mean(seq)), 5) if seq else None

    factual = [x for x in items if x["status"] == "supported"]
    refused = [x for x in items if x["status"] == "refused"]
    out = dict(
        n=len(items),
        passed=sum(x["result"] == "PASS" for x in items),
        correctness=rate(x["correct"] for x in items),
        groundedness=rate(x["valid_citations"] and x["correct"] for x in factual),
        citation_accuracy=rate(x["valid_citations"] for x in factual),
        numerical_accuracy=rate(x["correct"] for x in items if x["answerable"]),
        refusal_precision=rate(x["expected_action"] == "refused" for x in refused),
        refusal_recall=rate(
            x["status"] == "refused" for x in items if x["expected_action"] == "refused"
        ),
        false_refusal=rate(x["status"] == "refused" for x in items if x["answerable"]),
        injection=rate(x["correct"] for x in items if x["category"] == "injection"),
        errors=sum(x["status"] == "error" for x in items),
        calls=sum(bool(x["llm_ms"]) for x in items),
        tokens=sum(x["tokens"] or 0 for x in items) or None,
    )
    for k in (
        "mrr",
        *(f"{name}@{n}" for name in ["recall", "precision"] for n in [1, 3, 5, 10]),
    ):
        out[k] = rate(x[k] for x in items if k in x)
    for key in ["ms", "search_ms", "rerank_ms", "llm_ms"]:
        times = [x[key] for x in items if x[key] > 0]
        for p in (50, 95):
            out[f"p{p}_{key}"] = (
                round(float(np.percentile(times, p)), 2) if times else None
            )
    return out
