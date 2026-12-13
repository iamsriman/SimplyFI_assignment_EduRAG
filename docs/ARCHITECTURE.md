# Architecture

EduRAG is a single-user Windows application. Streamlit renders five views in one entry point. Local encoders and a ChromaDB PersistentClient are cached per Python process. A reentrant lock serializes index construction and CPU inference. The app binds to loopback. Stop it before external writes to its Chroma store.

## From original table to index

1. `src/ingestion/loader.py` reads UTF-8 bytes into Pandas frames without coercing blank strings. CSV shape, JSON object structure, duplicate headers, field presence and file size are checked. The seven-file allowlist keeps uploads separate. Each non-date column in each dated row yields one observation. Dataset, file, row, column, date, original header and raw value survive normalization.
2. File-specific mappings resolve indicator, geography, survey year, level, gender, social category, rank, institutional scope and attendance. Absent optional dimensions are omitted. A missing measurement goes to quarantine. Equal keys with equal Decimal values merge. Conflicting keys are withheld entirely. Every exception has a reason and duplicates link back to the canonical ID.
3. `src/ingestion/validator.py` reopens the original bytes with the standard CSV reader. It checks dates, dimensions, numeric equality, uniqueness, source coordinates and units, then reports suspicious ratios and gender subtotals. Raw inputs are never overwritten.
4. `src/retrieval/store.py` uses the real MiniLM tokenizer. AISHE observations must fit 256 tokens including special tokens. Generic passages split on tokenizer offsets with 32 tokens of overlap. A long Q&A context has a separate short question-answer pair. Oversized pairs fail ingestion. Context-only windows cannot supply a standalone mapped answer.
5. The CPU encoder processes batches of 32. NumPy validates shape, finiteness and L2 norm. Chroma receives supplied 384-dimensional embeddings, scalar metadata, IDs and texts with cosine HNSW. The collection has no default embedding function. BM25 reconstructs from the same checked JSON chunks.
6. Publication writes a generation-specific folder and collection, then checks counts, all IDs, a sample vector dimension and document equality. A manifest is atomically replaced after verification. Its fingerprint covers file hashes, schema, model revision, vector settings and upload mapping. A chunk file hash protects reloads. Older generations may remain on disk. The app cache key includes the collection name.

## From question to cited answer

`src/query_processor.py` normalizes text, preserves names and reporting periods, and resolves a restricted vocabulary against observed geographies. A single four-digit year denotes the survey start. Explicit year pairs must be consecutive. The parser rejects unknown terms, unsupported category intersections, invalid years and unsupported operations. Missing indicator, geography or year can trigger a clarification. Follow-ups inherit only unambiguous filters from the preceding supported turn. History never enters the evidence. There are zero rewrite API calls.

`src/retrieval/search.py` restricts Chroma with $in predicates and BM25 with the same eligible row indices. BM25 uses global corpus statistics. The three modes share the explicit constraints. Semantic requests up to 20 nearest records. Hybrid combines those and up to 20 BM25 results via the sum of 1 / (60 + one-based rank) for each appearance. Advanced adds implicit dimensions to the search text, scores up to 20 fused pairs on CPU and prioritizes exact dimensional matches. Parent deduplication precedes the final evidence gate. Scores retain their original meanings. Displayed cosine similarity equals 1 minus distance.

`src/aishe_catalog.py` derives indicator domains from original series headers, then keys observations by all applicable dimensions and unit. The exception ledger preserves provenance for equal national and social totals. Only AISHE uses this catalog. Uploads keep the top-k and similarity gate.

`src/rag_pipeline.py` runs ranked discovery for single lookups. `src/statistics.py` selects exact keys independently of rank and checks all compatible operands for operations, varying one axis at a time. Comparisons require complete operands. Trends require at least two values. Rankings include ties at the cutoff and exclude the national total when comparing locations. Partial series identify missing entries. Cross-state sums exclude national totals and non-additive rates. Differences use absolute magnitude. Change is later minus earlier. GER differences are percentage points. Relative change requires a nonzero starting value and rounds to two decimal places. Trends, rankings and sets over five records use Python directly.

`src/generation/providers.py` posts the question and qualifying evidence under a fixed system instruction. Provider-specific JSON envelopes share the same Pydantic result schema. The request has a total deadline, an inactivity timeout and limited exponential retry on transient transport or gateway failure. No retry on quota or authentication errors. The optional correction is one additional request, disabled by default. Tokens and latency are recorded where available.

`src/generation/guardrails.py` checks ordered citation IDs, namespace, complete quotes and exact extractive text. A one-record numerical answer may contain just the exact value or value and unit if the entire identifying quote is correct. The displayed text is always reconstructed from the evidence. This prevents an otherwise valid number from being reassigned to another state. Indian and international digit grouping are normalized. Decimal arithmetic is appended locally. A rejected structured extraction is discarded. Exact AISHE evidence can then supply a separately labeled deterministic recovery. The result records the validation outcome, method and supporting records. Uploads have no such recovery. HTTP and malformed-response failures are shown separately.

## Runtime paths

| Path | Contents |
|---|---|
| data/raw | Seven unchanged historical sources |
| storage/aishe/manifest.json | Current generation and ingestion statistics |
| storage/aishe/&lt;collection&gt; | Canonical records, chunks, exception ledger |
| storage/chroma | Local vector store |
| storage/upload-&lt;random ID&gt; | Isolated upload records and mapping |
| .cache/models | Two pinned Hugging Face snapshots |
| data/evaluation | Gold cases with raw coordinates |
| reports | Saved measurements, diagnostics, browser checks and test XML |

The evaluator independently reads specified series and dates from the raw files. The dashboard reads saved runs. Neither evaluation labels nor web pages are included in answer-time retrieval.

## Automatic startup

Streamlit calls src/startup.py before resolving a view. A shared cache keys validation on the source, model and index file metadata. The process lock serializes repairs. scripts/models.py streams pinned assets to temporary files and replaces each target only after a SHA-256 match. Transformers opens those verified paths locally. No process-wide Hugging Face offline setting is required. Missing or invalid generations use the same build function as scripts/ingest.py. A valid manifest and live collection count allow reuse. The reranker loads on the first eligible Advanced query. Inference uses two CPU threads and embedding batches of 32. Linux x86-64 installations select the CPU wheel. No private upload is reconstructed from the AISHE files.
