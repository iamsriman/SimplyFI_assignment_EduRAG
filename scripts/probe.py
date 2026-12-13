"""At most two calls per requested provider. Only public evidence."""

import sys

from src.config import REFUSE, REPORT, read, save, timestamp
from src.generation.guardrails import verify_reply
from src.generation.providers import ProviderError, configured, generate
from src.ingestion.loader import prepare
from src.retrieval.store import raw_files

if __name__ == "__main__":
    path = REPORT / "probes.json"
    log = read(path) if path.exists() else []
    rec = next(
        r
        for r in prepare(raw_files())[0]
        if r["year"] == "2021-22"
        and r["indicator"] == "Colleges"
        and r["geo"] == "Kerala"
    )
    for provider in sys.argv[1:]:
        for answerable, q in [
            (True, "How many colleges were in Kerala in 2021-22?"),
            (False, "What was the capital of France?"),
        ]:
            row = dict(
                timestamp=timestamp(),
                provider=provider,
                question=q,
                record=rec["text"],
                id=rec["id"],
                answerable=answerable,
            )
            try:
                row["requested"] = configured(provider)
                reply, meta = generate(provider, q, [rec], tokens=2500, retries=0)
                row.update(meta)
                row.update(
                    answer_found=reply.answer_found,
                    exact_refusal=reply.answer == REFUSE,
                    citation_count=len(reply.citation_ids),
                    quote_count=len(reply.evidence),
                )
                ok = (
                    verify_reply(reply, [rec], "aishe") == rec["text"]
                    if answerable
                    else (
                        not reply.answer_found
                        and reply.answer == REFUSE
                        and not reply.citation_ids
                        and not reply.evidence
                    )
                )
                row.update(
                    status="PASS" if ok else "FAIL",
                    answer=reply.answer if ok else "Withheld by validator",
                )
            except ProviderError as exc:
                row.update(status="BLOCKED", error=str(exc))
            print(row, flush=True)
            log.append(row)
            save(path, log)
            if "error" in row:
                break
