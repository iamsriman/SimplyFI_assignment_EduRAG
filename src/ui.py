import json
import uuid

import pandas as pd
import streamlit as st

from src.config import CROSS, MODEL, RAW, REPORT, SOURCE, read
from src.evaluation.metrics import summary
from src.generation.providers import DEFAULTS, LOCAL
from src.ingestion.loader import table
from src.rag_pipeline import ask
from src.retrieval.store import build, delete_upload

SUGGESTIONS = [
    "How many colleges were in Kerala in 2021-22?",
    "Show the gross enrolment ratio for Punjab in 2019-20.",
    "Difference in universities between Karnataka and Gujarat in 2020-21?",
]


def title(heading, subtitle):
    st.title(heading)
    st.caption(subtitle)


def score_table(rows):
    keys = [
        "id",
        "text",
        "file",
        "row",
        "column",
        "similarity",
        "semantic_rank",
        "keyword_rank",
        "fusion_rank",
        "rerank",
        "cross_rank",
    ]
    st.dataframe(
        pd.DataFrame([{k: r[k] for k in keys if k in r} for r in rows]),
        hide_index=True,
        width="stretch",
    )
    st.caption(
        "Similarity = 1 − cosine distance. Higher is closer. Ranks start at 1. Blank scores indicate an unused branch or exact lookup."
    )


def display(out):
    with st.chat_message("user"):
        st.text(out["question"])
    with st.chat_message("assistant", avatar=":material/school:"):
        if out["status"] == "error":
            st.error(out["error"])
        else:
            st.text(out["answer"])
        if out.get("rewritten"):
            st.caption("Resolved question")
            st.text(out["standalone"])
        details = [out["mode"], f"{out['ms']:,.0f} ms"]
        if out.get("method"):
            details.insert(0, out["method"])
        if out.get("reason") == "validation_failed" and out["status"] == "supported":
            st.caption(
                "The model response failed verification. This answer uses the exact source cells."
            )
        if out.get("reason") == "missing_evidence":
            st.caption("No complete matching source records.")
        if out.get("reason") == "unrecognized_terms":
            st.caption("Could not interpret all the requested terms.")
        if out["model"]:
            details.insert(0, out["model"])
        if out["tokens"]:
            details.append(f"{out['tokens']} tokens")
        st.caption("  ·  ".join(details))
        for i, r in enumerate(out["citations"], 1):
            with st.expander(f"Cited source [{i}]  ·  {r['file']}  ·  Row {r['row']}"):
                st.text(r["text"])
                if r["dataset"] == "aishe":
                    st.caption(
                        f"AISHE  /  {r['id']}  /  Column {r['column']}  /  {r['date']}"
                    )
                    st.text(r["label"] + "  →  " + r["raw"] + " " + r["unit"])
                    st.link_button("Measure of India · AISHE", SOURCE)
                else:
                    st.text(r["dataset"] + " / " + r["parent"])
                score_table([r])
        if out["retrieved"]:
            with st.expander(
                f"Retrieval explorer  ·  {len(out['retrieved'])} candidates"
            ):
                score_table(out["retrieved"])
                st.json(out["filters"], expanded=False)
                if out.get("operand_ids"):
                    st.json(
                        {
                            "operation": out["operation"] or "exact lookup",
                            "records_checked": out["operand_ids"],
                        },
                        expanded=False,
                    )


def chat(ns, info, index):
    s = st.session_state
    history = s.history.setdefault(ns, [])
    default = ns == "aishe"
    title(
        "AI Chat",
        "Historical AISHE surveys   /   2017–18 to 2021–22"
        if default
        else "Private workspace   /   " + ns,
    )
    consent = False
    if not default and s.provider != LOCAL:
        st.warning(
            "Hosted providers may retain your question and selected evidence. Never send sensitive or personal data."
        )
        consent = st.checkbox(
            "I consent to sending these records to " + s.provider,
            key="consent" + ns + s.provider,
        )
    q = None
    if not history:
        with st.container(border=True):
            st.subheader(
                "Explore higher education in India"
                if default
                else "Search your records"
            )
            if default:
                st.write(
                    "Ask about a state or All India. Include a survey year to get a cited figure."
                )
                c = st.columns(3)
                for col, label, v in zip(
                    c,
                    ["Observations", "Source files", "Geographies"],
                    [
                        info["chunks"],
                        len(info["files"]),
                        len(set(g for f in info["files"] for g in f["geo"])),
                    ],
                ):
                    col.metric(label, f"{v:,}")
            else:
                st.write("Use an exact mapped question or a phrase from a text record.")
        if default:
            st.subheader("Try a question")
            for example in SUGGESTIONS:
                if st.button(example, icon=":material/arrow_outward:", width="stretch"):
                    q = example
    for item in history:
        display(item)
    prompt = st.chat_input(
        "Ask about an indicator, place and survey year…"
        if default
        else "Search uploaded evidence…",
        max_chars=400,
    )
    q = prompt or q
    if q:
        with st.spinner("Checking records and citations…"):
            try:
                search = index(ns, info["collection"])
                previous = (
                    history[-1].get("filters")
                    if history and history[-1]["status"] == "supported"
                    else None
                )
                output = ask(
                    search,
                    q,
                    s.provider,
                    s.mode,
                    previous=previous,
                    consent=consent,
                    **s.options,
                )
            except Exception:
                st.error(
                    "Could not read or rank the local index. Check the model files and run the setup verifier."
                )
                return
        history.append(output)
        del history[:-25]
        st.rerun()


def datasets(ns, info, index):
    title("Dataset Manager", "Source coverage, previews and isolated uploads")
    if ns == "aishe":
        st.link_button("Ministry of Education · Measure of India", SOURCE)
    st.dataframe(
        pd.DataFrame(
            [
                dict(
                    source=f["file"],
                    rows=f["raw_rows"],
                    columns=f["columns"],
                    missing=f["missing_fields"],
                    units=", ".join(f["unit"]),
                    years=", ".join(f["year"]),
                )
                for f in info["files"]
            ]
        ),
        hide_index=True,
        width="stretch",
    )
    with st.expander("Preview records"):
        if ns == "aishe":
            n = st.selectbox("File", [f["file"] for f in info["files"]])
            st.dataframe(table(n, (RAW / n).read_bytes()).T, width="stretch")
        else:
            st.dataframe(
                pd.DataFrame(index(ns, info["collection"]).docs[:50]), hide_index=True
            )
    if ns != "aishe":
        confirm = st.checkbox("Permanently delete " + ns)
        if st.button("Delete upload", disabled=not confirm):
            delete_upload(ns)
            index.clear()
            st.session_state.history.pop(ns, None)
            st.rerun()
    st.subheader("Upload a dataset")
    st.caption(
        "UTF-8 CSV or JSON  ·  Up to 2 MB and 5,000 rows per file  ·  Stored locally on this computer"
    )
    files = st.file_uploader(
        "Select one or more files", type=["csv", "json"], accept_multiple_files=True
    )
    if files:
        st.info(
            "Files in this batch share a private index. Hosted chat requires explicit consent."
        )
        if len(files) > 5 or len({f.name for f in files}) != len(files):
            st.error("Select up to five unique filenames.")
            return
        inputs, mapping = {}, {}
        try:
            for f in files:
                inputs[f.name] = f.getvalue()
                df = table(f.name, inputs[f.name])
                st.text(f.name)
                st.caption(
                    f"{len(df)} rows · {len(df.columns)} fields · {(df == '').sum().sum()} blank cells"
                )
                st.dataframe(df.head(), hide_index=True)
                kind = st.radio(
                    "Record type", ["Text", "Q&A"], horizontal=True, key="type" + f.name
                )
                fields = ["question", "answer"] if kind == "Q&A" else ["text"]
                cols = list(df.columns)
                mapping[f.name] = {
                    key: st.selectbox(
                        key.title() + " column",
                        cols,
                        index=min(i, len(cols) - 1),
                        key=f.name + key,
                    )
                    for i, key in enumerate(fields)
                }
                if kind == "Q&A":
                    ctx = st.selectbox(
                        "Optional context column", [None, *cols], key=f.name + "ctx"
                    )
                    if ctx:
                        mapping[f.name]["context"] = ctx
                    if len(set(mapping[f.name].values())) != len(mapping[f.name]):
                        st.warning("Choose distinct columns.")
                        return
            if st.button("Build private index", type="primary"):
                bar = st.progress(0)
                name = "upload-" + uuid.uuid4().hex[:16]
                result = build(name, inputs, mapping, bar.progress)
                st.success(
                    f"Indexed {result['chunks']} chunks. Select {name} in the sidebar."
                )
                st.rerun()
        except Exception:
            st.error(
                "Invalid input or indexing failure. Check encoding, headers, mapped fields and extractive spans."
            )


def monitor(ns, info, index):
    title("Ingestion Monitor", info["timestamp"] + "  /  " + info["collection"])
    for col, k in zip(
        st.columns(4), ["observations", "accepted", "duplicates", "rejected"]
    ):
        col.metric(k.title(), f"{info['totals'][k]:,}")
    fields = [
        "file",
        "raw_rows",
        "observations",
        "accepted",
        "duplicates",
        "missing",
        "conflicts",
        "invalid",
        "metadata_errors",
        "rejected",
        "acceptance_pct",
        "parse_seconds",
    ]
    st.dataframe(pd.DataFrame(info["files"])[fields], hide_index=True, width="stretch")
    st.subheader("Index integrity")
    try:
        search = index(ns, info["collection"])
        st.success(
            f"ChromaDB · {search.col.count():,} vectors     /     BM25 · {search.bm.corpus_size:,} documents"
        )
    except Exception:
        st.error("Index unavailable")
    st.write(f"{MODEL}  ·  384 dimensions  ·  {info['max_tokens']} token limit")
    st.caption(
        f"Total {info['seconds']} s  /  Embedding {info['embedding_sec']} s  /  SHA-256 {info['fingerprint']}"
    )
    if info["missing_files"]:
        st.warning("Missing files · " + ", ".join(info["missing_files"]))
    with st.expander(f"Quality flags · {len(info['warnings'])}"):
        st.dataframe(pd.DataFrame(info["warnings"]), hide_index=True)
    st.download_button(
        "Download ingestion report", json.dumps(info, indent=2), "ingestion.json"
    )
    if ns == "aishe":
        st.download_button(
            "Download quarantine and duplicate ledger",
            (REPORT / "quarantine.json").read_bytes(),
            "quarantine.json",
        )


def dashboard(ns, info, index):
    import plotly.express as px
    title(
        "Evaluation Dashboard",
        "AISHE benchmark  /  Historical runs only  /  Local extraction and hosted samples shown separately",
    )
    items = []
    for name in ["local", "hosted"]:
        path = REPORT / (name + ".json")
        if path.exists():
            for run in read(path)["runs"].values():
                items.extend(run["cases"])
    if not items:
        st.info("NOT RUN · python -m scripts.evaluate")
        return
    cols = st.columns(5)
    for col, k in zip(cols, ["provider", "mode", "category", "answerable", "result"]):
        options = list(dict.fromkeys(x[k] for x in items))
        selected = col.selectbox(k.title(), ["All", *options])
        if selected != "All":
            items = [x for x in items if x[k] == selected]
    groups = []
    for provider, mode in dict.fromkeys((x["provider"], x["mode"]) for x in items):
        group = [x for x in items if x["provider"] == provider and x["mode"] == mode]
        groups.append(dict(provider=provider, mode=mode, **summary(group)))
    df = pd.DataFrame(groups)
    df["run"] = df["provider"] + " · " + df["mode"]
    fig = px.bar(
        df,
        x="run",
        y=["recall@5", "mrr", "correctness"],
        barmode="group",
        color_discrete_sequence=["#087E74", "#3E6592", "#E6A444"],
        labels={"run": "", "value": "Score", "variable": ""},
    )
    fig.update_layout(
        height=335,
        margin=dict(l=0, r=0, t=55, b=0),
        legend=dict(orientation="h", y=1.06, yanchor="bottom"),
        yaxis_range=[0, 1.03],
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(df.drop(columns="run"), hide_index=True, width="stretch")
    st.caption(
        "Blank metrics have no eligible cases. Hosted samples differ in size. Use the report for matched subsets."
    )
    with st.expander("Inspect individual questions"):
        st.dataframe(
            pd.DataFrame(items)[
                [
                    "case",
                    "provider",
                    "mode",
                    "question",
                    "expected",
                    "answer",
                    "result",
                    "reason",
                    "ms",
                ]
            ],
            hide_index=True,
        )
    st.download_button(
        "Export CSV", pd.DataFrame(items).to_csv(index=False), "results.csv"
    )
    st.download_button("Export JSON", json.dumps(items, indent=2), "results.json")


def settings(ns, info, index):
    title(
        "Settings",
        "Provider and retrieval mode are selected in the sidebar. Changes last for this session.",
    )
    st.subheader("Retrieval")
    opts = st.session_state.options
    with st.form("settings"):
        a, b = st.columns(2)
        k = a.slider("Final records", 1, 5, opts["k"])
        candidates = b.slider("Candidates per branch", 10, 40, opts["candidates"])
        threshold = a.slider(
            "Minimum cosine similarity", 0.0, 1.0, opts["threshold"], 0.01
        )
        constant = b.slider("RRF constant", 1, 100, opts["constant"])
        st.caption(CROSS + "  ·  Active in Advanced mode")
        st.subheader("Generation")
        a, b, c = st.columns(3)
        temperature = a.slider("Temperature", 0.0, 1.0, opts["temperature"], 0.05)
        tokens = b.slider("Maximum tokens", 250, 4000, opts["tokens"], 250)
        timeout = c.slider("Timeout in seconds", 5, 180, opts["timeout"])
        correction = st.checkbox(
            "Allow one extra generation request if the answer fails verification",
            value=opts.get("correction", False),
        )
        if st.form_submit_button("Save settings", type="primary"):
            opts.update(
                k=k,
                candidates=candidates,
                threshold=threshold,
                constant=constant,
                temperature=temperature,
                tokens=tokens,
                timeout=timeout,
                correction=correction,
            )
            st.success("Settings saved")
    st.caption(
        "Groq and Gemini model overrides use .env. The NVIDIA route is locked. Automatic provider switching is disabled."
    )
    st.dataframe(
        pd.DataFrame([dict(provider=p, default=m) for p, m in DEFAULTS.items()]),
        hide_index=True,
    )
