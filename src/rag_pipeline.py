"""Only approved evidence can cross the provider boundary."""

import re
from time import perf_counter

from src.config import REFUSE, clean, suspicious
from src.generation.guardrails import verify_reply
from src.generation.providers import LOCAL, ProviderError, configured, generate
from src.query_processor import Plan, calculate, fold, process
from src.retrieval.search import MODES
from src.statistics import render_answer, select


def evidence(search, plan, ranked, k, threshold):
    if search.ns != "aishe":
        term = fold(plan.standalone).strip(" ?.!")
        usable = [
            r
            for r in ranked[:k]
            if not suspicious(r["text"]) and r.get("similarity", -1) >= threshold
        ]
        exact = [
            r
            for r in usable
            if "question" in r and fold(r["question"]).strip(" ?.!") == term
        ]
        if exact:
            return (
                exact[:1]
                if len(
                    {
                        r["answer"]
                        for r in search.docs
                        if fold(r.get("question", "")).strip(" ?.!") == term
                    }
                )
                == 1
                else []
            )
        return [
            r
            for r in usable
            if "question" not in r
            and not r.get("context_only")
            and len(term) >= 4
            and re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", fold(r["text"]))
        ][:1]
    raise ValueError("Use the exact catalog for AISHE")


def ask(
    search,
    question,
    provider="Groq",
    mode="Advanced",
    k=5,
    candidates=20,
    threshold=0.45,
    previous=None,
    consent=False,
    temperature=0.0,
    tokens=2500,
    timeout=35,
    constant=60,
    retries=1,
    correction=False,
):
    t = perf_counter()
    question = clean(question)
    result = dict(
        question=question,
        model="",
        provider=provider,
        mode=mode,
        answer=REFUSE,
        status="refused",
        citations=[],
        retrieved=[],
        tokens=None,
        llm_ms=0,
        search_ms=0,
        rerank_ms=0,
        rewrite_calls=0,
    )

    def finish(**kwargs):
        return result | kwargs | dict(ms=round((perf_counter() - t) * 1000, 2))

    if not question or len(question) > 400:
        return finish(
            status="invalid", answer="Enter a question of 1 to 400 characters."
        )
    if suspicious(question):
        return finish(reason="unsafe")
    if mode not in MODES or not 1 <= k <= candidates <= 60:
        raise ValueError("Check retrieval configuration")
    plan = (
        process(question, search.catalog, previous)
        if search.ns == "aishe"
        else Plan(standalone=question)
    )
    if plan.message:
        return finish(
            status="refused" if plan.message == REFUSE else "clarify",
            answer=plan.message,
            reason=plan.reason,
        )
    aishe = search.ns == "aishe"
    result.update(
        standalone=plan.standalone,
        filters=plan.filters,
        rewritten=plan.rewritten,
        operation=plan.operation,
        required=plan.required,
        axis=plan.axis,
    )
    # Multi-record operations are exhaustive. Vector search is for discovery,
    # never a source of operand coverage or a veto on an exact cell.
    ranked = []
    if not plan.operation:
        ranked, timings = search.rank(plan.standalone, plan, mode, candidates, constant)
        result.update(**timings, retrieved=ranked)
    if aishe:
        t0 = perf_counter()
        rows, info = select(search.catalog, plan, ranked)
        result.update(**info, exact_ms=round((perf_counter() - t0) * 1000, 3))
        if plan.operation:
            result["retrieved"] = (
                [search.by_id[x] for x in info["operand_ids"]]
                if plan.operation == "rank"
                and not plan.headline
                and not plan.social_total
                else rows
            )
    else:
        rows = evidence(search, plan, ranked, k, threshold)
    if not rows:
        return finish(reason="missing_evidence")
    if any(r["dataset"] != search.ns or suspicious(r["text"]) for r in rows):
        return finish(reason="unsafe_evidence")
    try:
        suffix = calculate(rows, plan.operation)
    except ValueError as exc:
        return finish(reason="invalid_calculation", detail=str(exc))
    local_stats = aishe and (plan.operation in ("trend", "rank") or len(rows) > 5)
    method = "Python calculation" if local_stats else "Local extraction"
    if provider != LOCAL and not local_stats:
        try:
            result["model"] = configured(provider)
            if not aishe and not consent:
                raise ProviderError(
                    "Explicit consent required for hosted processing of uploads."
                )
            reply, meta = generate(
                provider, plan.standalone, rows, temperature, tokens, timeout, retries
            )
            result.update(meta)
            answer = verify_reply(reply, rows, search.ns)
            if correction and reply.answer_found and answer == REFUSE:
                revised, extra = generate(
                    provider, plan.standalone, rows, 0.0, tokens, timeout, 0
                )
                result.update(
                    correction_calls=1,
                    llm_ms=result["llm_ms"] + extra["llm_ms"],
                    tokens=(result["tokens"] or 0) + (extra["tokens"] or 0) or None,
                )
                answer = verify_reply(revised, rows, search.ns)
            if answer == REFUSE:
                if not aishe:
                    return finish(reason="validation_failed")
                method = "Deterministic recovery"
                result.update(reason="validation_failed", validation="rejected")
            else:
                result.update(validation="passed")
                method = provider + " verified extraction"
        except ProviderError as exc:
            return finish(
                answer="", status="error", reason="provider_error", error=str(exc)
            )
    if aishe:
        answer = render_answer(rows, plan, suffix, info)
        result.update(calculation=suffix)
    elif provider == LOCAL:
        answer = " ".join(r.get("answer", r["text"]) for r in rows)
    return finish(answer=answer, status="supported", citations=rows, method=method)
