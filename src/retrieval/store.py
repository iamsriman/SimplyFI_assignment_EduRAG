import json
import re
import shutil
import uuid
from functools import lru_cache
from threading import RLock
from time import perf_counter

import numpy as np

from src.config import (
    MODEL,
    RAW,
    REPORT,
    ROOT,
    STORE,
    digest,
    read,
    save,
    timestamp,
)
from src.ingestion.loader import FILES, prepare
from src.ingestion.validator import audit

LOCK = RLock()
SCHEMA = 3


@lru_cache
def client():
    import chromadb

    return chromadb.PersistentClient(path=str(STORE / "chroma"))


@lru_cache
def model(name=MODEL):
    import torch

    torch.set_num_threads(2)
    from sentence_transformers import CrossEncoder, SentenceTransformer

    cls = SentenceTransformer if name == MODEL else CrossEncoder
    return cls(str(ROOT / ".cache/models" / name), device="cpu", local_files_only=True)


def encode(texts):
    with LOCK:
        v = model().encode(
            texts, normalize_embeddings=True, batch_size=32, show_progress_bar=False
        )
    if (
        v.shape != (len(texts), 384)
        or not np.isfinite(v).all()
        or not np.allclose(np.linalg.norm(v, axis=1), 1, atol=0.001)
    ):
        raise ValueError("Invalid MiniLM vector")
    return v


def chunks(records):
    enc = model()
    limit = enc.max_seq_length - enc.tokenizer.num_special_tokens_to_add()
    for r in records:
        text = r["text"]
        offsets = enc.tokenizer(
            text, add_special_tokens=False, return_offsets_mapping=True, verbose=False
        )["offset_mapping"]
        if len(offsets) <= limit:
            yield dict(r, parent=r["id"])
            continue
        if r["dataset"] == "aishe":
            raise ValueError("Observation too long")
        if "question" in r:
            # Preserve the actual QA pair once. Never copy the answer onto
            # unrelated windows of a long supporting passage.
            pair = r["question"] + " " + r["answer"]
            if (
                len(enc.tokenizer(pair, verbose=False)["input_ids"])
                > enc.max_seq_length
            ):
                raise ValueError("Mapped question and answer exceed one chunk")
            yield dict(r, text=pair, parent=r["id"], id=r["id"] + "-qa")
            text = r.get("context", "")
            offsets = enc.tokenizer(
                text,
                add_special_tokens=False,
                return_offsets_mapping=True,
                verbose=False,
            )["offset_mapping"]
        for pos in range(0, len(offsets), limit - 32):
            part = text[
                offsets[pos][0] : offsets[min(len(offsets), pos + limit) - 1][1]
            ]
            if (
                len(enc.tokenizer(part, verbose=False)["input_ids"])
                > enc.max_seq_length
            ):
                raise ValueError("Unsafe split")
            yield dict(
                dataset=r["dataset"],
                file=r["file"],
                row=r["row"],
                parent=r["id"],
                id=f"{r['id']}-{pos}",
                text=part,
                context_only="question" in r,
            )
            if pos + limit >= len(offsets):
                break


def folder(ns):
    if not re.fullmatch("aishe|upload-[a-f0-9]{16}", ns):
        raise ValueError("Invalid namespace")
    return STORE / ns


def raw_files():
    return {n: (RAW / n).read_bytes() for n in FILES if (RAW / n).is_file()}


def signature(files, mapping=None):
    return dict(
        schema=SCHEMA if mapping is None else "upload-4",
        files={n: digest(b) for n, b in files.items()},
        mapping=mapping,
        model=MODEL,
        revision=read(ROOT / "models.json")[MODEL],
        dimensions=384,
        space="cosine",
        batch=32,
    )


def verify(col, docs, full=True):
    ids = [d["id"] for d in docs]
    if len(set(ids)) != len(ids) or col.count() != len(ids) or not ids:
        raise ValueError("Count mismatch")
    if full and set(col.get(include=[])["ids"]) != set(ids):
        raise ValueError("ID mismatch")
    sample = col.get(ids=[ids[0]], include=["embeddings", "documents"])
    if sample["documents"] != [docs[0]["text"]] or len(sample["embeddings"][0]) != 384:
        raise ValueError("Corrupt index")


def open_index(ns, full=True):
    base = folder(ns)
    info = read(base / "manifest.json")
    if ns == "aishe" and info["config"] != signature(raw_files()):
        raise ValueError("Inputs changed. Run ingestion.")
    gen = base / info["collection"]
    if (
        not gen.is_dir()
        or gen.parent != base
        or not info["collection"].startswith(ns + "-")
    ):
        raise ValueError("Invalid generation")
    if digest((gen / "chunks.json").read_bytes()) != info["chunk_hash"]:
        raise ValueError("Index metadata changed")
    docs = read(gen / "chunks.json")
    if len(docs) != info["chunks"] or info["dataset"] != ns:
        raise ValueError("Invalid manifest")
    if ns == "aishe":
        for label in ("quarantine", "records"):
            path = gen / (label + ".json")
            if label + "_hash" in info:
                if digest(path.read_bytes()) != info[label + "_hash"]:
                    raise ValueError("Damaged index sidecar")
            elif not isinstance(read(path), list):
                raise ValueError("Missing sidecar")
    col = client().get_collection(info["collection"], embedding_function=None)
    verify(col, docs, full)
    return info, docs, col


def build(ns="aishe", files=None, mapping=None, progress=lambda x: None, force=False):
    with LOCK:
        return _build(ns, files, mapping, progress, force)


def _build(ns, files, mapping, progress, force):
    start = perf_counter()
    base = folder(ns)
    if ns == "aishe":
        files = raw_files()
    cfg = signature(files, mapping)
    fp = digest(json.dumps(cfg, sort_keys=True).encode())
    if not force and (base / "manifest.json").exists():
        if read(base / "manifest.json")["fingerprint"] == fp:
            try:
                return open_index(ns)[0]
            except Exception:
                progress(0)
    if not files:
        raise ValueError("No inputs")
    records, issues, report = prepare(files, ns, mapping)
    if not records:
        raise ValueError("No valid records after cleaning")
    report["warnings"] = audit(records, files) if ns == "aishe" else []
    report["missing_files"] = sorted(set(FILES) - files.keys()) if ns == "aishe" else []
    print("Validated", report["totals"], flush=True)
    docs = list(chunks(records))
    name = ns + "-" + fp[:12] + "-" + uuid.uuid4().hex[:8]
    gen = base / name
    save(gen / "records.json", records)
    save(gen / "chunks.json", docs)
    save(gen / "quarantine.json", issues)
    del records
    col = client().create_collection(
        name,
        embedding_function=None,
        configuration={"hnsw": {"space": "cosine", "num_threads": 2}},
    )
    embedding_sec = 0
    try:
        for i in range(0, len(docs), 256):
            group = docs[i : i + 256]
            texts = [d["text"] for d in group]
            t = perf_counter()
            vectors = encode(texts)
            embedding_sec += perf_counter() - t
            col.add(
                ids=[d["id"] for d in group],
                embeddings=vectors,
                documents=texts,
                metadatas=[
                    {
                        k: v
                        for k, v in d.items()
                        if k not in ("text", "context", "question", "answer")
                    }
                    for d in group
                ],
            )
            progress(min(1.0, (i + len(group)) / len(docs)))
        verify(client().get_collection(name, embedding_function=None), docs)
    except Exception:
        client().delete_collection(name)
        raise
    info = dict(
        dataset=ns,
        collection=name,
        config=cfg,
        fingerprint=fp,
        timestamp=timestamp(),
        chunks=len(docs),
        chunk_hash=digest((gen / "chunks.json").read_bytes()),
        records_hash=digest((gen / "records.json").read_bytes()),
        quarantine_hash=digest((gen / "quarantine.json").read_bytes()),
        max_tokens=model().max_seq_length,
        embedding_sec=round(embedding_sec, 3),
        seconds=round(perf_counter() - start, 3),
        **report,
    )
    save(base / "manifest.json", info)
    if ns == "aishe":
        save(REPORT / "ingestion.json", info)
        save(REPORT / "quarantine.json", issues)
    return info


def delete_upload(ns):
    if ns == "aishe":
        raise ValueError("Protected")
    base = folder(ns)
    with LOCK:
        if base.resolve().parent != STORE.resolve():
            raise ValueError("Unsafe path")
        for col in client().list_collections():
            if col.name.startswith(ns + "-"):
                client().delete_collection(col.name)
        shutil.rmtree(base)
