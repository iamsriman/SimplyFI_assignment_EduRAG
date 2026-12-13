# EduRAG — Indian Higher Education Intelligence Assistant

EduRAG answers questions about seven historical All India Survey on Higher Education tables for the SimplyFI dataset chatbot assignment. The default path uses local MiniLM embeddings, persistent ChromaDB, lexical retrieval, a cross-encoder and an open-weight Groq model. The chat shows the source cells behind each answer.

## Streamlit Community Cloud

Use app.py as the entry point and Python 3.12. Deploy the project files at the repository root, including all seven CSVs under data/raw, scripts, src, model_files.json, models.json, requirements.txt and the reports folder for dashboard history. Set GROQ_API_KEY as a top-level Streamlit secret. Keep secrets out of the repository. The default is Groq openai/gpt-oss-20b. Local extractive works without an API key.

No terminal commands are needed on Cloud. The first session checks the two pinned model snapshots, downloads missing or damaged files from Hugging Face and validates their SHA-256 digests. It checks the manifest, CSV signature, chunk metadata and Chroma collection. Missing or invalid AISHE indexes trigger automatic ingestion with a progress bar. A verified generation is published before chat is enabled. A warm session reuses the cached resources. Ephemeral storage can be cleared on restart, so a later cold boot can rebuild. Network access, writable local storage and adequate memory are required. The retry button handles temporary startup failures.

The isolated Windows Streamlit test started without storage, models or credentials. Both models downloaded and all 13,784 vectors were built in a 282.84-second startup including verification. Two reruns reused the collection. See [startup results](reports/cloud_startup.json). This timing is specific to that machine. The deployed Linux instance has no verified measurement yet. Uploaded indexes are stored on the server and selectable by other sessions. Only use public test data on a shared deployment.

## Verification

The final isolated Pytest run passed 111 cases. Chrome showed all four expected answers or refusals. Both comparison requests passed Groq verification. The Assam lookup required deterministic recovery and the unrelated fee question stopped locally. An initial 19/21 fresh set revealed two relative-percentage misses. Those cases passed on replay and a subsequent set passed 12/12.

## Comparing statistics

Ask “In 2021–22, how many percentage points above the all-India gross enrolment ratio was Tamil Nadu? Show both rates and the difference.” The absolute rate gap is 18.6 percentage points. A relative comparison uses the reference rate as denominator, so Tamil Nadu is 65.49% above the national rate. Reversing a relative comparison changes the denominator. The system checks the actual direction against the source values.

[Latest assessment tests](TEST_REPORT.md) · [Detailed results](EVALUATION_REPORT.md) · [Comparison screenshot](screenshots/assessment-1.png)

## Earlier December 2026 repair

The original mixed-provider browser sample had 6 correct answers out of 17. The revised offline pipeline passed all 17 with matching CSV citations and passed 44/44 fresh questions across all seven tables. Two earlier held-out sets scored 53/59 and 41/46 on their first runs. See the [case-by-case test report](TEST_REPORT.md) and [evaluation by category](EVALUATION_REPORT.md) for the original misses and subsequent replays.

Three real Groq calls produced two verified extractions and one visibly labeled deterministic recovery. A fourth question about tuition fees stopped locally. [View the captured recovery](screenshots/review-17.png).

![Live Groq GER result with source](screenshots/review-15.png)

## Run on Windows

From the project folder, run `./run_windows.bat` in PowerShell. It reuses the project virtual environment and index, checks installed package versions, installs missing dependencies and downloads the pinned models on a fresh setup. Visit [the local application](http://127.0.0.1:8501). Stop with Ctrl+C. Use a short local project path with several GB free. The verified environment is 64-bit CPython 3.12.10 on Windows, with CPU PyTorch 2.8.0. First-run downloads require internet access.

For the repaired build on the review port, use the existing environment and open [the review instance](http://127.0.0.1:8531). An already running server can retain earlier imports. Restart it to pick up code changes.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8531
```

In VS Code, open the folder, choose **Python → Select Interpreter** and point to `.venv\Scripts\python.exe`. Use a terminal in the same folder. For manual installation on a new machine with the Python launcher, run these commands.

```powershell
py -3.12 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install --no-cache-dir -r requirements.txt
& $py -m scripts.models
& $py -m scripts.ingest
& $py -m scripts.verify_setup
& $py -m streamlit run app.py
```

On the development computer the Python launcher did not enumerate 3.12. The working alternative used `uv venv --python 3.12 .venv` and `uv pip install --python .venv\Scripts\python.exe pip -r requirements.txt --system-certs`. Direct dependencies are pinned. See [setup verification](reports/setup.json) and [model revisions](models.json). The ZIP excludes runtime caches and credentials.

## Credentials and data handling

For a fresh copy only, copy `.env.example` to `.env` and fill the keys for the chosen providers locally. Preserve an existing file. Groq is the default. No key is needed for **Local extractive**, ingestion or the local benchmark. Restart the app after configuration changes.

| Provider | Model verified in this workspace | Handling |
|---|---|---|
| Groq | `openai/gpt-oss-20b` | Open-weight default. The adapter also permits GPT-OSS 120B by explicit configuration. |
| OpenRouter | `nvidia/nemotron-3.5-lightning:free` | Locked ID, zero input and output price limits, routing fallback disabled. |
| Gemini | `gemini-3.1-flash-lite` | Explicit Flash Lite allowlist. |
| Local extractive | No hosted model | Returns verified source statements and deterministic arithmetic. |

Catalog discovery and live generation are separate checks. The provider adapters reject changed response identities and never switch providers. Use free-tier accounts and check [Groq limits](https://console.groq.com/docs/rate-limits), [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing) and [the exact NVIDIA listing](https://openrouter.ai/nvidia/nemotron-3.5-lightning%3Afree) before remote testing. Account billing state is outside the application. No billing or credit purchase is performed. The [raw probes](reports/probes.json) include failures. Hosted vendors can retain content. Avoid private or personal data.

## Using the five views

1. **AI Chat** starts with AISHE and Advanced retrieval. Ask “How many colleges were in Kerala in 2021-22?” then “What about 2019-20?” Expand a cited source to inspect the file, row, series column, date, exact value and scores. The explorer lists candidates, including uncited alternatives.
2. **Dataset Manager** previews each original. To create a private index, upload up to five UTF-8 CSV files or JSON arrays of flat objects. Select a text column or distinct question and answer columns, with optional supporting context. Build, then select the new upload in the sidebar. Use exact mapped questions or a phrase from a text record. Choose Local extractive to keep processing on this machine. Hosted upload chat requires consent. Delete the selected upload with the confirmation box.
3. **Ingestion Monitor** reconciles accepted, missing and duplicate cells, checks live index counts and exports the report and exception ledger.
4. **Evaluation Dashboard** filters actual historical AISHE runs by provider, mode, category, answerability and result. It exports the selected cases as CSV or JSON. Opening it makes no API calls.
5. **Settings** controls candidate pool, final depth, RRF constant, similarity floor, temperature, output tokens, total request deadline and an optional single correction. Select Hybrid to turn off reranking. Model changes outside the pinned route use the environment file.

## Architecture and grounding

```mermaid
flowchart LR
    A[CSV or JSON] --> B[Inspect schema and original coordinates]
    B --> C[Normalize dimensions and numeric values]
    C --> D[Independent audit]
    D --> E[Quarantine and duplicate ledger]
    D --> F[Token bounded records]
    F --> G[MiniLM 384]
    G --> H[Persistent cosine ChromaDB]
    F --> I[BM25 reconstruction data]
    H --> J[Validated generation manifest]
    I --> J
```

```mermaid
flowchart TD
    A[Question] --> B[Reject unsafe input or clarify missing constraints]
    B --> C[Resolve dataset and dimensions]
    C --> D[MiniLM and ChromaDB]
    C --> E[BM25 over eligible rows]
    D --> F[Semantic or RRF ranking]
    E --> F
    F --> G[Optional cross-encoder and dimension checks]
    G --> H[Verified evidence]
    C --> I[Exact AISHE key or complete eligible slice]
    I --> H
    H --> J[Selected LLM or local extraction]
    J --> K[Check schema, quotes, IDs and facts]
    K --> L[Cited answer or exact refusal]
```

The AISHE catalog reads the source headers and canonical records. A precise question selects an exact indicator, location, survey year, unit and applicable dimensions. Unqualified counts use published totals. For PTR the default is all institutions with regular and distance students. A single start year identifies one survey. Ask for a specific subgroup when prompted. Vector scores help discovery and remain visible. An exact match survives a low similarity score. General text and FAQ uploads use their own ranked candidates, thresholds and consent checks.

Comparisons can vary one dimension such as state, year, level or gender. Full slices support trends and competition rankings including tied ranks. The app names missing entries where a partial trend or ranking is usable. An incomplete pair yields the dataset refusal. Python computes absolute gaps, directional changes, percentage changes and compatible sums. Trends, rankings and operations over more than five cells run locally. If the selected provider returns a structured response that fails verification for exact AISHE evidence, the app marks the answer **Deterministic recovery**. Transport and schema failures surface separately.

Each statistic remains a single document. Both retrieval branches apply the same explicit filters. RRF adds reciprocal ranks with a default offset of 60. Advanced expands omitted totals, reranks the fused shortlist and checks dimension compatibility. Only qualified records enter the model prompt. A verified answer is rendered from those records. Unsupported requests return exactly **I could not find this information in the provided dataset.** Missing parameters can trigger a clarification. A transport or schema error appears as a provider error.

Try “Change in GER for India from 2017-18 to 2021-22?” for a percentage-point calculation. Try “Which three states had the most colleges in 2019-20?” or “Show Kerala GER year by year.” The engine refuses to add ratios or double-count national totals. It cannot answer current, predictive, causal or institution-specific questions. Read [dataset notes](docs/DATASET.md), [architecture](docs/ARCHITECTURE.md), [design decisions](docs/DESIGN_DECISIONS.md) and [limitations](docs/LIMITATIONS.md).

## Reproduce tests and measurements

Use the project interpreter from the manual example. Stop the server before rebuilding the index or running tests that write temporary collections. Preserve existing reports first if you need historical timings.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pip check
& $py -m scripts.verify_setup
& $py -m pytest -q --junitxml=reports/pytest.xml
& $py -m scripts.review browser17 holdout holdout_final holdout_confirm comparatives holdout_cloud holdout_direction
& $py -m scripts.report
```

First-pass held-out results stay in place. Subsequent runs write files ending in _replay.json. The browser17 output is refreshed. Run the following older benchmark separately if needed. It replaces dashboard measurements.

```powershell
& $py -m scripts.develop
& $py -m src.evaluation.benchmark
& $py -m scripts.evaluate
```

The optional python -m scripts.test_startup check downloads both snapshots to a new temporary project under .cache and builds an isolated index using the existing interpreter. For the latest Chrome test, verify the free quota and run python -m scripts.assessment_ui 8531 against a fresh instance. This refreshes the four case logs and five screenshots.

For the earlier Groq-only test, preserve the current logs, confirm free plan capacity, start the app on 8531 and run the preflight. Check the returned quota headers before the Chrome step. This uses the stored Groq probe and a fresh AppTest request, followed by two live Chrome questions and one local rejection. It replaces reports/streamlit_groq.json and the three review screenshots.

```powershell
& $py -m scripts.smoke_groq --preflight
& $py -m scripts.smoke_groq --browser 8531
& $py -m scripts.report
```

Optional original multi-provider network commands follow. Catalog checks make no completion calls. Only run the sample after checking free quotas. It attempts at most 26 generation requests with retries disabled. Report regeneration uses the stored run files. The browser test requires a running server and installed Chrome. Without `--live` it uses local extraction. It replaces the screenshots.

```powershell
& $py -m scripts.catalog
& $py -m scripts.probe Groq OpenRouter Gemini
& $py -m scripts.evaluate --hosted-sample
& $py -m scripts.report
& $py -m scripts.ui_test --live
```

### Historical measurements before the repair

On 100 questions, local Semantic, Hybrid and Advanced passed 92, 90 and 100 respectively. Recall@5 was 83.57%, 80.71% and 100%. Advanced includes deterministic filters and a vocabulary-specific parser. Groq passed 12 of 13 Advanced application cases. Each provider passed the common six cases with four live calls and two local rejections. Individual model probes varied. The longer Groq sample contained a false refusal. See the [test report](TEST_REPORT.md), [evaluation analysis](EVALUATION_REPORT.md), [ingestion summary](reports/ingestion.json), [compliance matrix](ASSIGNMENT_CHECKLIST.md) and [browser captures](screenshots/).

## Troubleshooting

- Missing model or an interrupted download — rerun `python -m scripts.models` with the project interpreter. Startup automatically validates the index and rebuilds stale generations. Use Retry startup after resolving connectivity issues.
- First query slow — the encoders are loaded lazily. Hybrid avoids the second model. Persisted indexes survive restarts.
- HTTP 401 or 403 — check the local key and model permissions. HTTP 429 — wait for the provider’s quota reset. With an empty completion or timeout, increase the deadline or choose a provider explicitly. Never remove the NVIDIA suffix.
- False refusal — inspect retrieval candidates and the named survey year. Use the exact level or rank from the preview. The checker can reject valid paraphrases. Lowering a similarity threshold cannot supply a missing observation.
- A fresh Windows installation needs Python 3.12 on PATH or the Python launcher. If port 8501 is occupied, stop the existing instance before starting a second one.
