import streamlit as st

from src.config import REPORT, STORE, read
from src.generation.providers import DEFAULTS, LOCAL, ProviderError, configured, setting
from src.retrieval.search import MODES, Search
from src.startup import startup
from src.ui import chat, dashboard, datasets, monitor, settings

st.set_page_config(
    page_title="EduRAG · Indian Higher Education", page_icon="🎓", layout="wide"
)
state = st.session_state


@st.cache_resource(max_entries=2)
def index(ns, version):
    return Search(ns)


def main():
    try:
        aishe = startup()
    except Exception as exc:
        st.error(
            "EduRAG startup failed. Check access to Hugging Face, the seven source CSVs and writable storage."
        )
        st.caption(type(exc).__name__)
        if st.button("Retry startup"):
            st.rerun()
        return
    pages = [
        ("AI Chat", "forum", chat),
        ("Dataset Manager", "folder_open", datasets),
        ("Ingestion Monitor", "monitoring", monitor),
        ("Evaluation Dashboard", "bar_chart", dashboard),
        ("Settings", "tune", settings),
    ]
    state.setdefault("history", {})
    state.setdefault(
        "options",
        dict(
            k=5,
            candidates=20,
            constant=60,
            threshold=0.45,
            temperature=0.0,
            tokens=2500,
            timeout=35,
        ),
    )
    with st.sidebar:
        st.header(":material/school: EduRAG")
        st.caption("Indian Higher Education Intelligence Assistant")
        page = st.radio(
            "Workspace", [x[0] for x in pages], label_visibility="collapsed"
        )
        st.divider()
        names = ["aishe"] + sorted(
            p.parent.name for p in STORE.glob("upload-*/manifest.json")
        )
        ns = st.selectbox(
            "Dataset",
            names,
            format_func=lambda x: "AISHE · India" if x == "aishe" else x,
            key="dataset",
        )
        providers = [*DEFAULTS, LOCAL]
        default = next(
            (
                p
                for p in providers
                if p.casefold() == setting("DEFAULT_PROVIDER", "Groq").casefold()
            ),
            "Groq",
        )
        provider = st.selectbox(
            "Provider",
            providers,
            index=providers.index(default) if default in providers else 0,
            key="provider",
        )
        try:
            name = configured(provider)
            st.caption(name)
            if provider != LOCAL:
                if not setting(provider.upper() + "_API_KEY"):
                    st.error("Missing API key")
                elif (REPORT / "probes.json").exists():
                    logs = [
                        r
                        for r in read(REPORT / "probes.json")
                        if r["provider"] == provider and r.get("requested") == name
                    ]
                    if logs:
                        outcomes = {r["answerable"]: r["status"] for r in logs}
                        st.caption(
                            f"Live probes · Answer {outcomes.get(True, 'NOT RUN')} / Raw refusal {outcomes.get(False, 'NOT RUN')}"
                        )
        except ProviderError as e:
            st.error(str(e))
        mode = st.selectbox("Retrieval", MODES, index=2, key="mode")
        st.caption(
            "Advanced uses CPU reranking."
            if mode == "Advanced"
            else "CPU reranking off"
        )
        if page == "AI Chat" and st.button(
            "Clear chat", icon=":material/delete_sweep:", width="stretch"
        ):
            state.history[ns] = []
    if ns != "aishe" and not (STORE / ns / "manifest.json").exists():
        st.error("Upload unavailable. Select AISHE or upload the dataset again.")
        return
    info = aishe if ns == "aishe" else read(STORE / ns / "manifest.json")
    view = next(f for title, _, f in pages if title == page)
    view(ns, info, index)


main()
