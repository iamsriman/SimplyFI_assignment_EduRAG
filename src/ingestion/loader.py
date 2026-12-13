import csv
import io
import json
import re
from collections import defaultdict
from decimal import Decimal
from time import perf_counter

import pandas as pd

from src.config import SOURCE, clean, digest, suspicious

FILES = [
    "aishe-" + x + ".csv"
    for x in (
        "states-enrolment",
        "states-institutions",
        "states-ger",
        "states-teachers",
        "ptr",
        "states-social",
        "headline",
    )
]
UNITS = dict(
    Universities="universities",
    Colleges="colleges",
    Teachers="teachers",
    Enrolment="enrolments",
    GER="%",
    GPI="index",
    PTR="pupils per teacher",
)
BOTH = "women and men"
ALL = "All categories"
FIELDS = (
    "indicator",
    "geo",
    "year",
    "level",
    "gender",
    "social",
    "rank",
    "scope",
    "attendance",
)
HEAD = {
    "Universities": "Universities",
    "Colleges": "Colleges",
    "Estimated student enrolment": "Enrolment, All levels, women and men",
    "Teachers": "Teachers, all teachers, women and men",
    "Gross Enrolment Ratio · All Categories": "GER, All categories, women and men",
    "Gender Parity Index · All Categories": "Gender parity index, All categories",
    "Pupil-Teacher Ratio · all institutions": "Pupils per teacher, all institutions, regular and distance students",
}


def table(name, b):
    if (
        not re.fullmatch(r"[\w .()-]{1,100}\.(csv|json)", name, re.IGNORECASE)
        or ".." in name
        or not 0 < len(b) <= 2_000_000
    ):
        raise ValueError(
            "Choose a local CSV/JSON file up to 2 MB with a simple filename."
        )
    text = b.decode("utf-8-sig")
    if "\0" in text:
        raise ValueError("Binary data")
    if name.lower().endswith(".csv"):
        rows = list(csv.reader(io.StringIO(text, newline=""), strict=True))
        if len(rows) < 2 or any(len(r) != len(rows[0]) for r in rows):
            raise ValueError("Empty or uneven CSV")
        cols, *body = rows
        df = pd.DataFrame(body, columns=cols)
    else:

        def unique(pairs):
            if len(dict(pairs)) != len(pairs):
                raise ValueError("Duplicate JSON key")
            return dict(pairs)

        rows = json.loads(
            text, object_pairs_hook=unique, parse_float=str, parse_int=str
        )
        if (
            not isinstance(rows, list)
            or not rows
            or not all(
                isinstance(r, dict)
                and all(isinstance(x, (str, bool, type(None))) for x in r.values())
                for r in rows
            )
        ):
            raise ValueError("Expected a JSON list of flat objects")
        cols = list(dict.fromkeys(k for r in rows for k in r))
        if len(cols) * len(rows) > 200000:
            raise ValueError("Too many cells")
        df = pd.DataFrame(rows).fillna("").astype(str)
    if (
        df.empty
        or len(df) > 5000
        or df.size > 200000
        or len(set(map(clean, cols))) != len(cols)
        or any(not clean(c) for c in cols)
    ):
        raise ValueError("Check headers, 5000 row limit and 200000 cell limit")
    return df


def number(x):
    s = clean(x)
    if not re.fullmatch(
        r"(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d+)?", s
    ):
        raise ValueError("invalid number")
    return Decimal(s.replace(",", ""))


def dimensions(file, label):
    i = FILES.index(file)
    if i == 6:
        label = HEAD[label] + " · All India"
    series, geo = label.rsplit(" · ", 1)
    ind, *parts = series.split(", ")
    ind = {"Gender parity index": "GPI", "Pupils per teacher": "PTR"}.get(ind, ind)
    if (
        not geo
        or ind
        not in [
            ("Enrolment",),
            ("Universities", "Colleges"),
            ("GER", "GPI"),
            ("Teachers",),
            ("PTR",),
            ("Enrolment",),
            UNITS,
        ][i]
    ):
        raise ValueError("series")
    keys = {
        "Enrolment": ["social" if i == 5 else "level", "gender"],
        "Teachers": ["rank", "gender"],
        "PTR": ["scope", "attendance"],
        "GER": ["social", "gender"],
        "GPI": ["social"],
    }.get(ind, [])
    d = dict(zip(keys, parts, strict=True))
    if ind == "Enrolment" and d.get("social") == ALL:
        d.pop("social")
        d["level"] = "All levels"
    return dict(indicator=ind, geo=geo, unit=UNITS[ind], **d)


def render(r):
    ind = r["indicator"]
    name = {
        "GER": "Gross enrolment ratio (GER)",
        "GPI": "Gender parity index (GPI)",
        "PTR": "Pupil-teacher ratio (PTR)",
        "Enrolment": "Estimated enrolment",
    }.get(ind, ind)
    desc = ", ".join([name] + [r[k] for k in FIELDS[3:] if k in r])
    return f"{r['geo']} · {r['year']} | {desc}: {r['value']} {r['unit']}."


def stats(name, df, b):
    return dict(
        file=name,
        sha256=digest(b),
        raw_rows=len(df),
        columns=len(df.columns),
        encoding="UTF-8",
        missing_fields=int((df == "").sum().sum()),
        duplicate_rows=int(df.duplicated().sum()),
        observations=0,
        accepted=0,
        duplicates=0,
        rejected=0,
        conflicts=0,
        missing=0,
        invalid=0,
        metadata_errors=0,
    )


def reconcile(groups, stats_by_name, issues):
    accepted = []
    for group in groups.values():
        first, *rest = group
        if (
            len({number(r["value"]) for r in group}) > 1
            or len({r["unit"] for r in group}) > 1
        ):
            for r in group:
                issues.append(dict(**r, reason="conflicts"))
        else:
            accepted.append(first)
            stats_by_name[first["file"]]["accepted"] += 1
            for r in rest:
                issues.append(dict(**r, reason="duplicates", canonical=first["id"]))
    return accepted


def prepare(files, namespace="aishe", mapping=None):
    issues, groups, sources, records = [], defaultdict(list), {}, []
    seen = set()
    for name, b in files.items():
        start = perf_counter()
        df = table(name, b)
        s = sources[name] = stats(name, df, b)
        aishe = namespace == "aishe"
        if aishe:
            if name not in FILES or df.columns[0] != "date":
                raise ValueError(f"Unexpected schema in {name}")
            s.update(
                dates=df.date.tolist(),
                series=len(df.columns) - 1,
                source=SOURCE,
                duplicate_series=len(df.columns) - len(set(map(clean, df.columns))),
            )
        elif (
            not mapping
            or name not in mapping
            or set(mapping[name])
            not in ({"text"}, {"question", "answer"}, {"question", "answer", "context"})
            or len(set(mapping[name].values())) != len(mapping[name])
            or not set(mapping[name].values()) <= set(df.columns)
        ):
            raise ValueError("Missing mapped column")
        for row, values in enumerate(df.itertuples(index=False, name=None), 2):
            if not aishe:
                s["observations"] += 1
                raw = dict(zip(df.columns, values))
                fields = {k: clean(raw[col]) for k, col in mapping[name].items()}
                r = dict(
                    dataset=namespace,
                    file=name,
                    row=row,
                    id=digest(f"{namespace}|{name}|{row}".encode())[:16],
                    **fields,
                )
                signature = tuple(sorted(fields.items()))
                if not fields or not all(fields.values()):
                    reason = "missing"
                elif suspicious(" ".join(fields.values())) or (
                    "context" in fields and fields["answer"] not in fields["context"]
                ):
                    reason = "invalid"
                elif signature in seen:
                    reason = "duplicates"
                else:
                    seen.add(signature)
                    r["text"] = " ".join(fields.values())
                    records.append(r)
                    s["accepted"] += 1
                    continue
                issues.append(dict(**r, reason=reason))
                continue
            date = values[0]
            for col, (label, value) in enumerate(zip(df.columns[1:], values[1:]), 2):
                s["observations"] += 1
                r = dict(
                    dataset="aishe",
                    file=name,
                    row=row,
                    column=col,
                    label=label,
                    date=date,
                    raw=value,
                    id=f"a{FILES.index(name)}-{row}-{col}",
                    source=SOURCE,
                )
                try:
                    if not re.fullmatch("20[0-9]{2}-04-01", date):
                        raise ValueError("date")
                    r.update(
                        dimensions(name, clean(label)),
                        year=date[:4] + "-" + str(int(date[:4]) + 1)[-2:],
                    )
                except (ValueError, KeyError):
                    issues.append(dict(**r, reason="metadata_errors"))
                    continue
                try:
                    r.update(value=str(number(value)))
                except ValueError:
                    issues.append(
                        dict(**r, reason="invalid" if clean(value) else "missing")
                    )
                    continue
                r["text"] = render(r)
                groups[tuple(r.get(k) for k in FIELDS)].append(r)
        s["parse_seconds"] = round(perf_counter() - start, 4)
    records += reconcile(groups, sources, issues)
    for r in issues:
        s = sources[r["file"]]
        s[r["reason"]] += 1
        s["rejected"] += int(r["reason"] != "duplicates")
    for s in sources.values():
        assert s["observations"] == s["accepted"] + s["rejected"] + s["duplicates"]
        s["acceptance_pct"] = round(100 * s["accepted"] / s["observations"], 2)
        subset = [r for r in records + issues if r["file"] == s["file"]]
        for key in ("indicator", "unit", "geo", "year"):
            s[key] = sorted(set(r[key] for r in subset if key in r))
    totals = {
        k: sum(s[k] for s in sources.values())
        for k in (
            "raw_rows",
            "observations",
            "accepted",
            "duplicates",
            "rejected",
            "conflicts",
            "missing",
            "invalid",
            "metadata_errors",
            "missing_fields",
        )
    }
    totals["acceptance_pct"] = round(100 * len(records) / totals["observations"], 3)
    return records, issues, dict(files=list(sources.values()), totals=totals)
