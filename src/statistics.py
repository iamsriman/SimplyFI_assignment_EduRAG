"""Exact source selection and factual presentation. Never aggregate vector hits."""

from decimal import Decimal

from src.ingestion.loader import ALL, BOTH, FIELDS
from src.query_processor import matches


def select(catalog, plan, ranked):
    score_by_id = {r["id"]: r for r in ranked}
    selected = {k: v[0] for k, v in plan.required.items()}
    rows, missing = [], []
    for value in plan.required.get(plan.axis, [None]):
        if plan.axis:
            selected[plan.axis] = value
        r = catalog.resolve(selected, plan.headline, plan.social_total)
        if r is None:
            missing.append(value or selected["geo"])
            continue
        if r["dataset"] != "aishe" or not matches(r, plan.required):
            raise ValueError("Source mismatch")
        # Semantic candidates supply scores only. All facts come from the selected key.
        scores = score_by_id.get(r["id"], {})
        row = {
            **r,
            **{
                k: scores[k]
                for k in (
                    "similarity",
                    "semantic_rank",
                    "keyword_rank",
                    "fusion_rank",
                    "rerank",
                    "cross_rank",
                )
                if k in scores
            },
        }
        rows.append(row)
    info = dict(missing=missing, matched=len(rows), operand_ids=[r["id"] for r in rows])
    if missing and plan.operation not in ("rank", "trend"):
        return [], info
    if plan.operation == "trend":
        rows.sort(key=lambda r: r["year"])
        if len(rows) < 2:
            return [], info
    if plan.operation == "rank":
        rows.sort(key=lambda r: r[plan.axis])
        rows.sort(key=lambda r: Decimal(r["value"]), reverse=not plan.ascending)
        if not rows:
            return [], info
        last = None
        for i, r in enumerate(rows, 1):
            current = Decimal(r["value"])
            if current != last:
                place = i
            r["place"] = place
            last = current
        if plan.limit:
            rows = [r for r in rows if r["place"] <= plan.limit]
    return rows, info


def statement(r):
    place, year, value = r["geo"], r["year"], r["value"]
    ind = r["indicator"]
    dims = [
        r[k]
        for k in FIELDS[3:]
        if k in r and r[k] not in (BOTH, ALL, "All levels", "all teachers")
    ]
    scope = f" ({', '.join(dims)})" if dims else ""
    if ind in ("Colleges", "Universities"):
        return f"{place} had {value} {r['unit']} in {year}."
    if ind == "Teachers":
        return f"{place} reported {value} teachers{scope} in {year}."
    if ind == "Enrolment":
        return f"{place} reported an estimated {value} enrolments{scope} in {year}."
    label = {
        "GER": "Gross enrolment ratio",
        "GPI": "Gender parity index",
        "PTR": "Pupil-teacher ratio",
    }[ind]
    suffix = {
        "GER": "%",
        "GPI": "",
        "PTR": " pupils per teacher",
    }[ind]
    return f"{place} · {year} — {label}{scope} was {value}{suffix}."


def render_answer(rows, plan, suffix, info):
    lines = []
    for i, r in enumerate(rows, 1):
        prefix = f"{r['place']}. " if "place" in r else ""
        lines.append(f"{prefix}{statement(r)} [{i}]")
    if plan.operation == "rank":
        scope = "locations" if plan.axis == "geo" else plan.axis + "s"
        lines.insert(
            0,
            f"{'Lowest' if plan.ascending else 'Highest'} first among {info['matched']} reporting {scope}. Ties share a rank.",
        )
    if info["missing"]:
        lines.append("Unavailable: " + ", ".join(info["missing"]) + ".")
    if suffix:
        lines.append(suffix)
    return "\n".join(lines)
