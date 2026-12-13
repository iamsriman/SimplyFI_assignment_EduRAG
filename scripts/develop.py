from src.config import REPORT, save
from src.rag_pipeline import LOCAL, ask
from src.retrieval.search import Search

if __name__ == "__main__":
    s = Search()
    examples = [
        "What was the GPI in Manipur in 2019-20?",
        "How many colleges did Goa have in 2018-19?",
        "Bihar women UG enrolment 2020-21",
        "Total teachers for Assam 2017-18",
        "All India GER 2021-22",
        "How many women professors in Kerala in 2020-21?",
        "What was the faculty salary in Assam in 2017-18?",
        "What was the weather in Goa in 2018-19?",
        "What was the GDP of Manipur in 2019-20?",
        "Colleges in Ladakh in 2017-18?",
    ]

    from src.retrieval.store import encode

    dev = []
    for q in examples:
        out = ask(s, q, LOCAL, threshold=-1)
        nearest = s.col.query(
            query_embeddings=encode([q]), n_results=1, include=["distances"]
        )
        dev.append(
            dict(
                question=q,
                nearest=1 - nearest["distances"][0][0],
                answer=out["answer"],
                eligible=[x["similarity"] for x in out["citations"]],
                ms=out["ms"],
            )
        )
        print(dev[-1], flush=True)
    save(REPORT / "development.json", dev)
