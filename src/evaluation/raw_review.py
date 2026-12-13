"""Independent oracle. Read named cells directly, with no import of production parsing, lookup or formatting."""

import csv
import re
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache

from src.config import RAW, REFUSE


@lru_cache
def table(name):
    with (RAW / name).open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    return rows[0], rows


def cells(case):
    name = case["file"]
    headers, matrix = table(name)
    labels = case.get("columns")
    if "series" in case:
        labels = [
            h
            for h in headers
            if h.startswith(case["series"] + " · ") and not h.endswith(" · All India")
        ]
        if case.get("states_only"):
            excluded = {
                "Andaman & Nicobar Islands",
                "Chandigarh",
                "Dadra & Nagar Haveli and Daman & Diu",
                "Delhi",
                "Jammu & Kashmir",
                "Ladakh",
                "Lakshadweep",
                "Puducherry",
            }
            labels = [x for x in labels if x.split(" · ")[-1] not in excluded]
    assert labels
    result = []
    for date in case["dates"]:
        i = [r[0] for r in matrix].index(date)
        for label in labels:
            j = headers.index(label)
            value = matrix[i][j]
            result.append(
                dict(
                    file=name,
                    row=i + 1,
                    column=j + 1,
                    label=label,
                    date=date,
                    raw=value,
                )
            )
    if case["category"] == "ranking":
        result = [r for r in result if r["raw"]]
        result.sort(key=lambda r: r["label"])
        result.sort(key=lambda r: Decimal(r["raw"]), reverse=not case.get("bottom"))
        limit = case["limit"]
        boundary = Decimal(result[limit - 1]["raw"])
        result = [r for r in result[:limit] if r] + [
            r for r in result[limit:] if Decimal(r["raw"]) == boundary
        ]
    return result


def assess(case, out):
    action = case.get("action", "supported")
    gold = cells(case) if "file" in case else []
    if action == "supported":
        assert gold and all(r["raw"] for r in gold)
    if case["category"] == "missing" and gold:
        assert any(not r["raw"] for r in gold)
    actual = out["citations"]
    answer = out["answer"]
    # Require exact ordered coordinates, headers, raw cells, value and citation bindings.
    cited = len(actual) == len(gold) and all(
        all(r.get(k) == v for k, v in g.items())
        and r["dataset"] == "aishe"
        and Decimal(r["value"]) == Decimal(g["raw"])
        for g, r in zip(gold, actual)
    )
    calc = ""
    if action == "supported":
        lines = [x for x in answer.splitlines() if re.search(r"\[\d+\]$", x)]
        visible = len(lines) == len(gold)
        for n, (g, line) in enumerate(zip(gold, lines), 1):
            start = int(g["date"][:4])
            year = f"{start}-{(start + 1) % 100:02}"
            geo = (
                g["label"].split(" · ")[-1]
                if case["file"] != "aishe-headline.csv"
                else "All India"
            )
            numeric = (
                line.split(f"in {year}")[0]
                if " had " in line or " reported " in line
                else line.split(" was ")[-1]
            )
            visible &= (
                f"[{n}]" in line
                and year in line
                and geo in line
                and re.search(
                    r"(?<![\d.])" + re.escape(g["raw"]) + r"(?!\d|\.\d)", numeric
                )
                is not None
            )
            # Check the qualifiers in the actual answer independently of the
            # machine-readable IDs. A correct number under a wrong label fails.
            series = g["label"].split(" · ")[0]
            parts = series.split(", ")
            for qualifier in parts[1:]:
                if qualifier not in (
                    "women and men",
                    "All levels",
                    "All categories",
                    "all teachers",
                ):
                    visible &= qualifier in line
            units = {
                "GER": "%",
                "Gross Enrolment Ratio": "%",
                "Gender parity index": "index",
                "Gender Parity Index": "index",
                "Pupils per teacher": "pupils per teacher",
                "Pupil-Teacher Ratio": "pupils per teacher",
                "Teachers": "teachers",
                "Enrolment": "enrolments",
                "Estimated student enrolment": "enrolments",
                "Colleges": "colleges",
                "Universities": "universities",
            }
            visible &= units[parts[0]] in line
            if case["category"] == "ranking":
                rank = 1 + next(
                    j
                    for j, x in enumerate(gold)
                    if Decimal(x["raw"]) == Decimal(g["raw"])
                )
                visible &= line.startswith(f"{rank}. ")
        if case["category"] in ("directed", "relative"):
            a, b = (Decimal(g["raw"]) for g in gold)
            x, y = (g["label"].split(" · ")[-1] for g in gold)
            direction = "above" if a > b else "below" if a < b else "equal to"
            if case["category"] == "relative":
                p = abs((a / b - 1) * 100).quantize(
                    Decimal(".01"), rounding=ROUND_HALF_UP
                )
                calc = f"Relative difference: {p}%."
            else:
                calc = f"Difference: {abs(a - b)} {case['unit']}."
            calc += f" {x} was {direction} {y}."
            visible &= answer.endswith(calc)
        if case["category"] in ("comparison", "percentage", "change", "sum"):
            a, b = (Decimal(g["raw"]) for g in gold)
            if case["category"] == "percentage":
                calc = (
                    "Percentage change: "
                    + str(
                        ((b / a - 1) * 100).quantize(
                            Decimal(".01"), rounding=ROUND_HALF_UP
                        )
                    )
                    + "%."
                )
            else:
                title, value = {
                    "comparison": ("Difference", abs(b - a)),
                    "change": ("Change", b - a),
                    "sum": ("Sum", a + b),
                }[case["category"]]
                unit = case.get("unit", "enrolments")
                calc = f"{title}: {value} {unit}."
            visible &= answer.endswith(calc)
        ok = out["status"] == action and cited and visible
    else:
        ok = (
            not actual
            and out["status"] == action
            and (
                answer == REFUSE
                if action == "refused"
                else answer != REFUSE
                and bool(answer)
                and case.get("focus", "").casefold() in answer.casefold()
            )
        )
    return dict(
        question=case["question"],
        category=case["category"],
        expected=action,
        expected_cells=gold,
        expected_calculation=calc,
        actual=answer,
        status=out["status"],
        correct=bool(ok),
        cited=[
            {
                k: r[k]
                for k in ("id", "file", "row", "column", "date", "label", "raw", "unit")
            }
            for r in actual
        ],
        citation_ok=cited if actual else None,
        false_refusal=action == "supported" and out["status"] == "refused",
        unsupported_answer=out["status"] == "supported"
        and (action != "supported" or not ok),
        trace={
            k: out[k]
            for k in (
                "required",
                "operation",
                "reason",
                "method",
                "validation",
                "ms",
                "llm_ms",
                "model",
                "matched",
                "missing",
            )
            if k in out
        },
    )


def summarize(rows):
    return dict(
        n=len(rows),
        correct=sum(r["correct"] for r in rows),
        answerable=sum(r["expected"] == "supported" for r in rows),
        false_refusals=sum(r["false_refusal"] for r in rows),
        unsupported_answers=sum(r["unsupported_answer"] for r in rows),
        accurate_citations=sum(r["citation_ok"] is True for r in rows),
        cited_answers=sum(r["citation_ok"] is not None for r in rows),
    )
