# Assignment compliance and evidence

Reviewed against the original one-page brief found locally as Assignment.pdf and all eight pages of EduRAG_Master_Prompt_AISHE_ChromaDB.pdf. The supplied filename differs from the one in the request. Scores are observed measurements. PASS indicates the feature or check was demonstrated within the stated scope.

## Current assessment and deployment checks

| Criterion | Result | Evidence |
|---|---|---|
| Brief steps 1–4, source handling, embeddings and vector store | PASS | Isolated Windows cold start, two pinned downloads, 13,784 vectors, two warm reruns in reports/cloud_startup.json |
| Steps 5–7, retrieval and grounded generation | PASS | Chroma discovery for single facts and exhaustive dimensions for calculations. Both exact Tamil Nadu comparisons passed Groq verification. reports/assessment_ui.json |
| Step 8, Streamlit | PASS | Five new Chrome captures, screenshots/assessment-home.png and assessment-1 through 4 |
| Step 9, recorded chatbot checks | PASS | TEST_REPORT.md includes 12 fresh cases plus 4 live cases with expected, actual and grounding |
| Groq direct extraction on Assam lookup | FAIL | Model response failed verification. The app showed the correct cited 26 universities as deterministic recovery |
| Local unsupported refusal | PASS | Correct exact text and no provider call on tuition |
| Automatic repair paths | PASS | Real empty startup, simulated invalid manifests and collections, file digest and atomic replacement tests |
| Tests and comparisons | PASS | 111 tests in separate run. Initial concurrent PyTorch memory error retained in narrative. 17/17 original cases and 12/12 fresh questions |
| Actual public Linux boot | NOT RUN | No remote deployment was performed. The owner must deploy these changes to the connected repository |
| Submission links | NOT RUN | Provide public Streamlit URL, GitHub URL and Drive recording URL separately |

The earlier experiment sections below preserve their original scope. The reviewed brief lists six deliverables. The package includes all six.

## Repair acceptance checks, 14 December 2026

| Check | Status | Evidence |
|---|---|---|
| Original mixed browser sample replayed locally | PASS | All 17 supplied questions in Pytest and reports/browser17.json, previously 6 correct in the browser and 10 supported by the old local path |
| Diagnose the four original post-parse refusals precisely | BLOCKED | Old local citations match. Original hosted messages and validation logs were absent |
| Seven-source generalization, offline | PASS | Final fresh 44/44 including 31 exact citation sets. Earlier first passes retained in EVALUATION_REPORT.md |
| Disambiguation, safety, wrong dimensions and absent records | PASS | tests/test_generalization.py, tests/test_safety.py and reports/pytest.xml |
| Live Groq application behavior | PASS | Two validated facts, one labeled recovery, one local refusal in reports/streamlit_groq.json |
| Groq extraction on the gender comparison | FAIL | Case 17 failed validation. Both source records and Python difference are displayed |
| Full hosted regression replay | NOT RUN | Three hosted requests in the requested smoke test |

The original provider comparison, 100-case benchmark and their targets below are historical. The repair kept the same Groq configuration.

## Authoritative assignment

| Requirement | Result | Evidence |
|---|---|---|
| Load and clean CSV/JSON | PASS | Seven source files, multi-file upload tests, original coordinates, 272 blanks and 584 repeated facts in reports/ingestion.json |
| Searchable documents | PASS | src/ingestion/loader.py and src/retrieval/store.py preserve complete statistical observations |
| Sentence Transformers embeddings | PASS | reports/setup.json, 13,784 normalized MiniLM vectors, length 384 |
| Persistent ChromaDB | PASS | Reopened and checked IDs, dimensions, count and sample document in a separate process |
| Retrieve top-k | PASS | src/retrieval/search.py, reports/local.json, screenshot 03 |
| Generate with an open-weight LLM | PASS | Groq openai/gpt-oss-20b, 10 live calls in the 13-case Advanced sample |
| Enforce dataset-only grounding and required exact refusal | PASS | src/generation/guardrails.py, tests/test_safety.py, screenshot 05. False refusals tracked below |
| Streamlit chat | PASS | run_windows.bat, app.py and screenshots 01–06 |
| Factual, paraphrase and out-of-scope tests | PASS | TEST_REPORT.md includes expected, actual and grounding labels for 13 executed cases |

All six deliverable groups are in the private package. The original data is in data/raw, the source in app.py, src and scripts, dependencies in requirements.txt, instructions in README.md, browser captures in screenshots and the test table in TEST_REPORT.md.

## Master brief by section

| Section | Result | Evidence and scope |
|---|---|---|
| 1 Objective | PASS | Working local assistant with cited answers, quotas limited to samples |
| 2 Inspection | PASS | PROGRESS.md, docs/DATASET.md, reports/setup.json |
| 3 Mandatory workflow | PASS | Assignment table above |
| 4 Historical data | PASS | All seven inputs, 35 rows, 2,928 series, 14,640 dated cells, source and reuse caveat in docs/DATASET.md |
| 5 Stack | PASS | requirements.txt, models.json and successful setup verification |
| 6 Providers | PASS | Three discovered IDs and live generation with each, exact identity checks and no model fallback. Individual failures below |
| 7 Ingestion | PASS | File hashes, normalized schema, quarantine, independent audit, chunks, vectors, reload and BM25 reconstruction |
| 8 Retrieval | PASS | Semantic, Hybrid and Advanced each run for all 100 cases. Multi-record calculations use exact canonical slices |
| 9 Conversation | PASS | In-session history by namespace, follow-up test, fresh retrieval and clarification |
| 10 Grounding | PASS | Development calibration, required instructions, typed JSON, citation, quote and number checks. Optional correction disabled by default |
| 11 Security | PASS | Injection, malformed files, isolation, consent, model substitution and response error tests |
| 12 Citations | PASS | Screenshot 03 shows original cell, verified guide link and scores |
| 13 Five views | PASS | reports/ui.json and 13 screenshots |
| 14 Evaluation framework | PASS | data/evaluation/questions.json, all 100 local questions, independent raw-cell check and metrics |
| 15 Comparisons | PASS | Matched modes and provider subsets in EVALUATION_REPORT.md. Four generated answers per common Advanced provider sample |
| 16 Organization | PASS | Direct Python package structure. Shared HTTP adapter and callable Streamlit views avoid repeated code |
| 17 QA | PASS | 111 Pytest cases, live probes, integrated browser tests and saved results |
| 18 Performance | PASS | Cached CPU models, bounded context, batches, optional rerank, explicit timeouts and reuse on startup |
| 19 Documentation | PASS | README, docs, test and evaluation reports, reproducible commands and diagrams |
| 20 Screenshots | PASS | Chat, factual answer, evidence, paraphrase, refusal, provider, manager, invalid file, upload, isolation, ingestion, dashboard and settings |
| 21 Submission | PASS | Private source package created by scripts/package.py. Runtime index, user uploads, environment and keys excluded |
| 22 Execution | PASS | PROGRESS.md and machine-readable evidence in reports |
| 23 Acceptance audit | PASS | Mandatory audit above and additional checks below |
| 24 Integrity | PASS | Raw API failures retained, mocked tests labeled, scores reported with scopes |
| 25 Final report | PASS | README.md, TEST_REPORT.md, EVALUATION_REPORT.md and this matrix |

## Additional acceptance checks and unresolved items

| Check | Result | Observation or recovery |
|---|---|---|
| Original files, token-aware stable observations and separate user namespaces | PASS | tests/test_ingestion.py, tests/test_rag.py |
| Real Groq API identity and latest two raw probes | PASS | reports/catalog.json and reports/probes.json |
| Exact free NVIDIA API identity and latest two raw probes | PASS | Earlier empty and invalid responses retained. No alternative route used |
| Gemini identity, earlier factual call and latest raw refusal | PASS | reports/hosted.json and reports/probes.json |
| Latest Gemini raw factual probe | FAIL | Returned text did not satisfy validation. Use the explicit correction option if quota permits. No unverifiable answer displayed |
| All answers grounded among emitted factual statements in the sampled Groq Advanced run | PASS | 9 of 9 matched expected statements and citations |
| Groq Advanced false refusal target at most 5% | FAIL | 1 of 10 answerable cases, Q066. Both operands are present. Deterministic local extraction passed |
| Semantic and Hybrid 95% Recall@5 target | FAIL | 83.57% and 80.71%. Both missed totals in short repetitive series |
| Advanced local targets including numerics and refusals | PASS | 100/100 including 70 factual, 25 refusals and 5 clarifications. Bounded benchmark |
| Upload isolation, Q&A JSON, invalid file and deletion | PASS | Screenshots 08–10 and browser log. Upload test fixture removed |
| End-to-end Windows startup and persistent reuse | PASS | run_windows.bat launched the existing environment on 127.0.0.1 port 8501 |
| All 100 hosted questions on each provider | NOT RUN | Account-specific capacity was not established for this volume. Check account dashboards before any expansion |
| Independent human adjudication and second clean Windows installation | NOT RUN | Programmatic gold verification and the current Windows workspace were used |
| Public redistribution rights | BLOCKED | Data retains upstream conditions. Confirm the source permissions before public release. No publication performed |

The mandatory core is ready for private review. This is not a guarantee of unrestricted coverage or perfect model behavior.
