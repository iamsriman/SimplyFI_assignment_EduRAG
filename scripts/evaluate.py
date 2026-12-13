import argparse
import time

from src.config import REPORT, ROOT, digest, read, save, timestamp
from src.evaluation.metrics import score, summary
from src.generation.providers import DEFAULTS, LOCAL
from src.rag_pipeline import ask
from src.retrieval.search import MODES, Search

SAMPLE = [1, 3, 7, 13, 26, 30, 35, 46, 61, 66, 71, 86, 91]
COMPARE = [1, 7, 30, 61, 71, 91]


def run(hosted=False):
    search = Search()
    path = ROOT / "data/evaluation/questions.json"
    cases = read(path)
    assert len(cases) == 100
    for c in cases:
        for gold in c["evidence"]:
            r = search.by_id[gold["id"]]
            assert all(r[k] == v for k, v in gold.items()), (c["case"], gold)
    dest = "hosted" if hosted else "local"
    result = dict(
        started=timestamp(),
        fingerprint=search.info["fingerprint"],
        questions_sha=digest(path.read_bytes()),
        runs={},
    )
    # Warm both local encoders before comparing elapsed times.
    ask(search, "Total teachers for Assam 2017-18", LOCAL)
    for provider in list(DEFAULTS) if hosted else [LOCAL]:
        for mode in MODES if not hosted or provider == "Groq" else ["Advanced"]:
            sample = (
                (SAMPLE if mode == "Advanced" and provider == "Groq" else COMPARE)
                if hosted
                else range(1, 101)
            )
            rows = []
            for i in sample:
                c = cases[i - 1]
                o = ask(search, c["question"], provider, mode, retries=0)
                rows.append(score(c, o))
                if hosted:
                    print(
                        provider,
                        mode,
                        c["case"],
                        rows[-1]["result"],
                        rows[-1]["reason"],
                        flush=True,
                    )
                    if "429" in o.get("error", "") or "401" in o.get("error", ""):
                        break
                    if o["llm_ms"] and provider == "Groq":
                        time.sleep(6)
            stats = summary(rows)
            print(provider, mode, stats, flush=True)
            result["runs"][provider + " / " + mode] = dict(metrics=stats, cases=rows)
            result["updated"] = timestamp()
            save(REPORT / (dest + ".json"), result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--hosted-sample",
        action="store_true",
        help="Only after checking quotas. Up to 26 requests.",
    )
    run(parser.parse_args().hosted_sample)
