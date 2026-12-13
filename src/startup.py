"""Shared, idempotent startup for the public corpus only."""

import streamlit as st

from scripts.models import download
from src.config import RAW, ROOT, STORE, read
from src.ingestion.loader import FILES
from src.retrieval.store import LOCK, build, model, open_index


def revision():
    manifest = STORE / "aishe/manifest.json"
    paths = [
        manifest,
        ROOT / "models.json",
        ROOT / "model_files.json",
        STORE / "chroma/chroma.sqlite3",
    ]
    paths.extend(RAW / f for f in FILES)
    for repo, files in read(ROOT / "model_files.json").items():
        paths.extend(ROOT / ".cache/models" / repo / name for name in files)
    try:
        gen = manifest.parent / read(manifest)["collection"]
        if gen.parent == manifest.parent:
            paths.extend(
                gen / name
                for name in ("records.json", "quarantine.json", "chunks.json")
            )
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return tuple(
        (p.name, p.stat().st_mtime_ns, p.stat().st_size)
        if p.is_file() and p.suffix != ".sqlite3"
        else (p.name, p.is_file())
        for p in paths
    )


def ensure(notify):
    with LOCK:
        download(lambda msg: notify(0.02, msg))
        notify(0.06, "Checking AISHE files and ChromaDB")
        if not all((RAW / f).is_file() for f in FILES):
            raise FileNotFoundError("Missing AISHE source file")
        try:
            info, _, col = open_index("aishe")
        except Exception:
            notify(0.10, "Preparing AISHE records and loading MiniLM")
            model.cache_clear()
            build(
                force=True,
                progress=lambda p: notify(
                    0.10 + 0.85 * p, f"Embedding and indexing AISHE records · {p:.0%}"
                ),
            )
            notify(0.96, "Verifying source records and vectors")
            info, _, col = open_index("aishe")
        return info, col


@st.cache_resource(show_spinner=False, max_entries=1)
def ready(version):
    bar = st.progress(0, text="Preparing EduRAG for first use")
    try:
        return ensure(lambda p, msg: bar.progress(p, text=msg))
    finally:
        bar.empty()


def startup():
    version = revision()
    info, col = ready(version)
    try:
        if col.count() == info["chunks"]:
            return info
    except Exception:
        pass
    ready.clear()
    return ready(revision())[0]
