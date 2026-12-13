import re
from time import perf_counter

import numpy as np
from rank_bm25 import BM25Okapi

from src.aishe_catalog import Catalog
from src.config import CROSS
from src.query_processor import matches

from .store import LOCK, encode, model, open_index

MODES = ["Semantic", "Hybrid", "Advanced"]


def tokenize(s):
    return re.findall(r"\d+(?:[.-]\d+)*|[^\W\d_]+", s.casefold())


def where(filters):
    clauses = [{k: {"$in": vs}} for k, vs in filters.items()]
    return {"$and": clauses} if len(clauses) > 1 else (clauses[0] if clauses else None)


def fusion(branches, constant=60):
    scores = {}
    for branch in branches:
        for rank, id_ in enumerate(branch, 1):
            scores[id_] = scores.get(id_, 0) + 1 / (constant + rank)
    return sorted(scores, key=scores.get, reverse=True)


class Search:
    def __init__(self, ns="aishe"):
        self.ns = ns
        self.info, self.docs, self.col = open_index(ns)
        self.catalog = Catalog(self.info, self.docs) if ns == "aishe" else None
        self.by_id = {r["id"]: r for r in self.docs}
        self.geos = {r["geo"] for r in self.docs if "geo" in r}
        self.bm = BM25Okapi([tokenize(r["text"]) or ["_"] for r in self.docs])
        self.groups = {}
        for i, r in enumerate(self.docs):
            self.groups.setdefault(
                (r.get("indicator"), r.get("year"), r.get("geo")), []
            ).append(i)

    def eligible(self, filters):
        if not filters:
            return list(range(len(self.docs)))
        return [
            i
            for ind in filters["indicator"]
            for y in filters["year"]
            for g in filters["geo"]
            for i in self.groups.get((ind, y, g), [])
            if matches(self.docs[i], filters)
        ]

    def rank(self, query, plan, mode="Advanced", candidates=20, constant=60):
        start = perf_counter()
        filters = plan.filters
        pool = self.eligible(filters)
        if not pool:
            return [], dict(search_ms=0, rerank_ms=0)
        n = min(len(pool), candidates)
        expanded = query
        if mode == "Advanced" and plan.required:
            expanded += " | " + ", ".join(
                v for vs in plan.required.values() for v in vs
            )
        v = encode([expanded])
        result = self.col.query(
            query_embeddings=v, n_results=n, where=where(filters), include=["distances"]
        )
        sem = result["ids"][0]
        info = {
            id_: dict(similarity=round(1 - dist, 6), semantic_rank=i)
            for i, (id_, dist) in enumerate(zip(sem, result["distances"][0]), 1)
        }
        ids = sem
        if mode != "Semantic":
            scores = self.bm.get_batch_scores(tokenize(expanded), pool)
            keyword = [
                self.docs[pool[j]]["id"]
                for j in np.argsort(-np.array(scores), kind="stable")[:n]
            ]
            for i, id_ in enumerate(keyword, 1):
                info.setdefault(id_, {})["keyword_rank"] = i
            ids = fusion([sem, keyword], constant)[:candidates]
            for i, id_ in enumerate(ids, 1):
                info[id_]["fusion_rank"] = i
        t = perf_counter()
        if mode == "Advanced" and ids:
            with LOCK:
                scores = model(CROSS).predict(
                    [(expanded, self.by_id[k]["text"]) for k in ids],
                    batch_size=16,
                    show_progress_bar=False,
                )
            for k, s in zip(ids, scores):
                info[k]["rerank"] = round(float(s), 5)
            ids.sort(key=lambda k: info[k]["rerank"], reverse=True)
            for rank, k in enumerate(ids, 1):
                info[k]["cross_rank"] = rank
            # A subgroup cannot answer a question about the overall total.
            ids.sort(key=lambda k: not matches(self.by_id[k], plan.required))
        elapsed = perf_counter() - t
        if self.ns != "aishe":
            # Keep a direct question hit ahead of sibling context chunks.
            term = query.casefold().strip(" ?!.")
            ids.sort(
                key=lambda k: (
                    self.by_id[k].get("question", "").casefold().strip(" ?!.") != term
                )
            )
        seen = set()
        ranked = []
        for k in ids:
            row = self.by_id[k]
            if (
                row["parent"] not in seen
                and row["dataset"] == self.ns
                and matches(row, filters)
            ):
                ranked.append(dict(**row, **info[k]))
                seen.add(row["parent"])
        return ranked, dict(
            search_ms=round((t - start) * 1000, 2), rerank_ms=round(elapsed * 1000, 2)
        )
