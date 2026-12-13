"""Recheck accepted cells using csv and Decimal independently of the frame loader."""

import csv
import io
from decimal import Decimal

from .loader import BOTH, FIELDS, UNITS


def audit(records, files):
    matrices = {
        f: list(csv.reader(io.StringIO(b.decode("utf-8-sig"))))
        for f, b in files.items()
    }
    seen = set()
    values = {}
    warnings = []
    for r in records:
        a = matrices[r["file"]]
        i, j = r["row"] - 1, r["column"] - 1
        key = tuple(r.get(k) for k in FIELDS)
        n = Decimal(a[i][j].strip().replace(",", ""))
        year = int(a[i][0][:4])
        if (
            key in seen
            or a[0][j] != r["label"]
            or a[i][j] != r["raw"]
            or n != Decimal(r["value"])
            or not n.is_finite()
            or n < 0
            or r["year"] != f"{year}-{(year + 1) % 100:02d}"
            or UNITS[r["indicator"]] != r["unit"]
            or (
                "headline" not in r["file"]
                and not r["label"].endswith(" · " + r["geo"])
            )
            or r.get("gender", BOTH) not in [BOTH, "women", "men"]
            or any(
                r[k] not in r["label"]
                for k in FIELDS[3:]
                if k in r
                and "headline" not in r["file"]
                and not (r[k] == "All levels" and "All categories" in r["label"])
            )
        ):
            raise ValueError("Audit failed " + r["id"])
        seen.add(key)
        if (
            (r["indicator"] == "GER" and n > 100)
            or (r["indicator"] == "GPI" and n > 3)
            or (r["indicator"] == "PTR" and n > 100)
        ):
            warnings.append(dict(id=r["id"], reason="Check large ratio", value=str(n)))
        if "gender" in r and r["indicator"] != "GER":
            values.setdefault(key[:4] + key[5:], {})[r["gender"]] = (r["id"], n)
    for group in values.values():
        if len(group) == 3:
            delta = group[BOTH][1] - group["women"][1] - group["men"][1]
            if delta:
                warnings.append(
                    dict(
                        id=group[BOTH][0],
                        reason="Gender total difference",
                        delta=str(delta),
                    )
                )
    return warnings
