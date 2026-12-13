"""Build the query vocabulary and exact lookup keys from this index and its source headers."""

import csv
from collections import defaultdict

from src.config import RAW, STORE, read
from src.ingestion.loader import ALL, BOTH, FIELDS, FILES, dimensions

# These are labels for totals actually published in the source series.
TOTALS = {
    "gender": BOTH,
    "social": ALL,
    "level": "All levels",
    "rank": "all teachers",
    "scope": "all institutions",
    "attendance": "regular and distance students",
}
TERRITORIES = {
    "Andaman & Nicobar Islands",
    "Dadra & Nagar Haveli and Daman & Diu",
    "Chandigarh",
    "Delhi",
    "Jammu & Kashmir",
    "Ladakh",
    "Lakshadweep",
    "Puducherry",
}


def key(row):
    return tuple(row.get(k) for k in (*FIELDS, "unit"))


class Catalog:
    def __init__(self, info, docs):
        self.values = defaultdict(set)
        self.axes = defaultdict(set)
        self.domains = defaultdict(set)
        self.units = {}
        self.index = {}
        self.aliases = {}
        self.sources = defaultdict(set)
        for file in info["files"]:
            name = file["file"]
            with (RAW / name).open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.reader(stream)
                for label in next(reader)[1:]:
                    try:
                        spec = dimensions(name, label)
                    except (KeyError, ValueError):
                        continue  # invalid series remain quarantined
                    self.sources[spec["indicator"]].add(name)
                    for field, value in spec.items():
                        self.values[field].add(value)
                        self.domains[spec["indicator"], field].add(value)
                self.values["year"].update(file["year"])
        for r in docs:
            if r["dataset"] != "aishe" or key(r) in self.index:
                raise ValueError("Invalid or duplicate AISHE key")
            self.index[key(r)] = r
            ind = r["indicator"]
            if self.units.setdefault(ind, r["unit"]) != r["unit"]:
                raise ValueError("Conflicting indicator units")
            self.axes[ind].add(frozenset(k for k in FIELDS[3:] if k in r))
        for duplicate in read(STORE / "aishe" / info["collection"] / "quarantine.json"):
            if duplicate["reason"] != "duplicates":
                continue
            canonical = self.index.get(key(duplicate))
            if (
                canonical
                and canonical["id"] == duplicate["canonical"]
                and canonical["value"] == duplicate["value"]
            ):
                self.aliases[canonical["id"], duplicate["file"]] = duplicate
        self.years = sorted(self.values["year"])
        self.geos = self.values["geo"]

    def resolve(self, selection, headline=False, social_total=False):
        row = self.index.get(key(selection))
        if not row:
            return None
        if headline or social_total:
            name = FILES[6 if headline else 5]
            return row if row["file"] == name else self.aliases.get((row["id"], name))
        return row

    def defaults(self, indicator, selected):
        requested = set(selected).intersection(FIELDS[3:])
        shapes = [shape for shape in self.axes[indicator] if requested <= shape]
        if not shapes:
            return None
        # Unqualified enrolment uses the all-levels total, also published
        # under all social categories. Never synthesize a level x caste cell.
        shape = next((x for x in shapes if "level" in x), shapes[0])
        return {k: [TOTALS[k]] for k in FIELDS[3:] if k in shape}
