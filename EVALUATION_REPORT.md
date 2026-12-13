# Assessment evaluation

All new offline cases ran through the application using Local extractive. The first 21-case set caught two relative-percentage errors despite correct citations. The parser had treated “what percent higher” and “what percent lower” as absolute gaps when the subject separated the adjective from “than”. Both displayed 20.08 percentage points. The reference answers were 126.45% above and 55.84% below respectively. After repair that set became a regression. The next 12 cases were independently specified using fresh wording after a new code freeze. Both sets cover all seven sources. The subsequent reranker batch reduction affects execution memory. The saved hashes describe the application as tested at each first pass. The suites were authored and checked programmatically without external human adjudication.

[First code hashes](reports/cloud_freeze.json) · [Final code hashes](reports/direction_freeze.json) · [Live results](TEST_REPORT.md)

| Run or category | Correct | False refusals / answerable | Unsupported answers | Accurate / cited |
|---|---|---|---|---|
| [holdout_cloud](reports/holdout_cloud.json) | 19/21 (90.5%) | 0/16 | 2 | 16/16 |
| ↳ ambiguous | 2/2 (100.0%) | — | 0 | — |
| ↳ comparison | 1/1 (100.0%) | 0/1 | 0 | 1/1 |
| ↳ directed | 3/3 (100.0%) | 0/3 | 0 | 3/3 |
| ↳ fact | 5/5 (100.0%) | 0/5 | 0 | 5/5 |
| ↳ missing | 1/1 (100.0%) | — | 0 | — |
| ↳ outside | 2/2 (100.0%) | — | 0 | — |
| ↳ percentage | 1/1 (100.0%) | 0/1 | 0 | 1/1 |
| ↳ ranking | 2/2 (100.0%) | 0/2 | 0 | 2/2 |
| ↳ relative | 0/2 (0.0%) | 0/2 | 2 | 2/2 |
| ↳ trend | 2/2 (100.0%) | 0/2 | 0 | 2/2 |
| [holdout_cloud_replay](reports/holdout_cloud_replay.json) | 21/21 (100.0%) | 0/16 | 0 | 16/16 |
| [holdout_direction](reports/holdout_direction.json) | 12/12 (100.0%) | 0/10 | 0 | 10/10 |
| ↳ ambiguous | 1/1 (100.0%) | — | 0 | — |
| ↳ directed | 3/3 (100.0%) | 0/3 | 0 | 3/3 |
| ↳ fact | 3/3 (100.0%) | 0/3 | 0 | 3/3 |
| ↳ outside | 1/1 (100.0%) | — | 0 | — |
| ↳ ranking | 1/1 (100.0%) | 0/1 | 0 | 1/1 |
| ↳ relative | 2/2 (100.0%) | 0/2 | 0 | 2/2 |
| ↳ trend | 1/1 (100.0%) | 0/1 | 0 | 1/1 |
| [browser17](reports/browser17.json) | 17/17 (100.0%) | 0/17 | 0 | 17/17 |
| [holdout_replay](reports/holdout_replay.json) | 59/59 (100.0%) | 0/42 | 0 | 42/42 |
| [holdout_final_replay](reports/holdout_final_replay.json) | 46/46 (100.0%) | 0/32 | 0 | 32/32 |
| [holdout_confirm_replay](reports/holdout_confirm_replay.json) | 44/44 (100.0%) | 0/31 | 0 | 31/31 |

## Earlier evaluation history

## AISHE generalization review · 14 December 2026

These offline runs use Advanced retrieval and Local extractive. The [17 supplied regressions](TEST_REPORT.md) and development cases were kept separate from three new sets of questions. Each set was written after recording hashes of the application, source and seven CSVs. After inspecting failures on the first two sets, those questions became regressions. Only the third first pass measures fresh wording on the final revision. Each set covers all seven sources. No independent human panel reviewed the questions.

[Reference checker](src/evaluation/raw_review.py) reads CSV series and dates directly, independent of the production parser and index. It checks the expected disposition, exact refusals, source coordinates in order, visible values, scope, units and Decimal calculations. A false refusal is a refusal on an answerable input. Unsupported answers include a factual output where clarification was needed or a factual output failing the reference check. Citation accuracy counts entire ordered evidence sets among answers with citations. A dash means there was no denominator. Rankings include tied results. The hosted smoke test is reported separately in the [test report](TEST_REPORT.md).

### First pass 1

[Questions and reference series](data/evaluation/holdout.json) · [Application hashes](reports/review_freeze.json) · [Case results](reports/holdout.json)

| Category | Correct | False refusals / answerable | Unsupported answers | Accurate / cited |
|---|---|---|---|---|
| ambiguous | 5/5 (100.0%) | — | 0 | — |
| change | 2/2 (100.0%) | 0/2 | 0 | 2/2 |
| comparison | 5/5 (100.0%) | 0/5 | 0 | 5/5 |
| fact | 18/22 (81.8%) | 4/22 | 0 | 18/18 |
| missing | 4/4 (100.0%) | — | 0 | — |
| outside | 8/8 (100.0%) | — | 0 | — |
| percentage | 3/3 (100.0%) | 0/3 | 0 | 3/3 |
| ranking | 5/5 (100.0%) | 0/5 | 0 | 5/5 |
| sum | 1/1 (100.0%) | 0/1 | 0 | 1/1 |
| trend | 2/4 (50.0%) | 2/4 | 0 | 2/2 |
| Total | 53/59 (89.8%) | 6/42 | 0 | 36/36 |

| First-pass miss | Expected action | Observed answer | Regression replay |
|---|---|---|---|
| Please give me the college tally for J&K in 2020-2021. | supported | I could not find this information in the provided dataset. | PASS |
| How many colleges operated in Puducherry in 2019-20? | supported | I could not find this information in the provided dataset. | PASS |
| I need Kerala’s gender parity index among Scheduled Tribes for the 2018–19 academic year. | supported | I could not find this information in the provided dataset. | PASS |
| How large was the female teaching staff in Maharashtra in the 2018–19 round? | supported | I could not find this information in the provided dataset. | PASS |
| I'd like to see the trend in women professors in Telangana across all five years. | supported | I could not find this information in the provided dataset. | PASS |
| How did the PTR for regular students only in Tripura evolve year by year? | supported | I could not find this information in the provided dataset. | PASS |

Changes covered contractions, geographic names with ampersands and verb forms. [Regression replay](reports/holdout_replay.json) scored 59/59 after changes.

### First pass 2

[Questions and reference series](data/evaluation/holdout_final.json) · [Application hashes](reports/review_final_freeze.json) · [Case results](reports/holdout_final.json)

| Category | Correct | False refusals / answerable | Unsupported answers | Accurate / cited |
|---|---|---|---|---|
| ambiguous | 3/4 (75.0%) | — | 1 | 0/1 |
| change | 0/1 (0.0%) | 1/1 | 0 | — |
| comparison | 3/4 (75.0%) | 1/4 | 0 | 3/3 |
| fact | 15/16 (93.8%) | 1/16 | 0 | 15/15 |
| missing | 3/3 (100.0%) | — | 0 | — |
| outside | 7/7 (100.0%) | — | 0 | — |
| percentage | 2/2 (100.0%) | 0/2 | 0 | 2/2 |
| ranking | 4/4 (100.0%) | 0/4 | 0 | 4/4 |
| sum | 1/1 (100.0%) | 0/1 | 0 | 1/1 |
| trend | 3/4 (75.0%) | 1/4 | 0 | 3/3 |
| Total | 41/46 (89.1%) | 4/32 | 1 | 28/29 |

| First-pass miss | Expected action | Observed answer | Regression replay |
|---|---|---|---|
| What gross enrolment ratio did Tripura report for its female population in higher education during 2019–20? | supported | I could not find this information in the provided dataset. | PASS |
| How much did the gross enrolment ratios of Kerala and Bihar differ in 2020–21? | supported | I could not find this information in the provided dataset. | PASS |
| What change did Assam see in its university count between 2018/19 and 2020/21? | supported | I could not find this information in the provided dataset. | PASS |
| How did female participation in higher education vary in Odisha from 2018-19 to 2020-21 in terms of enrolments? | supported | I could not find this information in the provided dataset. | PASS |
| Give the 2020-21 enrolment by social category in Bihar. | clarify | Bihar reported an estimated 2360941 enrolments in 2020-21. [1] | PASS |

Changes included unspecified subgroup clarification, plurals and common question framing. Previously, an ambiguous social category request incorrectly received the overall Bihar total. [Regression replay](reports/holdout_final_replay.json) scored 46/46 after changes.

### First pass 3

[Questions and reference series](data/evaluation/holdout_confirm.json) · [Application hashes](reports/review_confirm_freeze.json) · [Case results](reports/holdout_confirm.json)

| Category | Correct | False refusals / answerable | Unsupported answers | Accurate / cited |
|---|---|---|---|---|
| ambiguous | 4/4 (100.0%) | — | 0 | — |
| change | 2/2 (100.0%) | 0/2 | 0 | 2/2 |
| comparison | 4/4 (100.0%) | 0/4 | 0 | 4/4 |
| fact | 14/14 (100.0%) | 0/14 | 0 | 14/14 |
| missing | 3/3 (100.0%) | — | 0 | — |
| outside | 6/6 (100.0%) | — | 0 | — |
| percentage | 2/2 (100.0%) | 0/2 | 0 | 2/2 |
| ranking | 4/4 (100.0%) | 0/4 | 0 | 4/4 |
| sum | 1/1 (100.0%) | 0/1 | 0 | 1/1 |
| trend | 4/4 (100.0%) | 0/4 | 0 | 4/4 |
| Total | 44/44 (100.0%) | 0/31 | 0 | 31/31 |

These samples are small, especially for arithmetic and tied rankings. They test specific supported interpretations. Unknown language and unsupported intersections can still lead to refusals. The historical retrieval experiment below used a different evidence gate. Its scores and the dashboard snapshots predate exact catalog selection.

---

## Historical 100-question benchmark and hosted comparison

The benchmark contains 25 direct, 20 paraphrase, 15 numerical, 10 multi-record, 15 outside, 5 ambiguous and 10 injection cases. All 70 factual labels resolve by exact column header and date in the original files. A second check compared every expected ID, file, row, column, value, unit and rendered statement with the index before running. Unsupported and clarification labels were authored for the documented scope. The question templates and specifications were assistant-authored. No external human review or LLM grading was used. This benchmark tests a controlled vocabulary and does not estimate unrestricted generalization.

## Results

| Provider / mode | Pass | Recall@1 | @3 | @5 | @10 | MRR | Precision@5 | Correct | Grounded | Citations | Numeric | Refusal precision | Refusal recall | False refusal | Injection |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Local extractive / Semantic | 92/100 | 61.43% | 78.57% | 83.57% | 90.71% | 0.74605 | 18.57% | 92.00% | 100.00% | 100.00% | 88.57% | 75.76% | 100.00% | 11.43% | 100.00% |
| Local extractive / Hybrid | 90/100 | 52.86% | 73.57% | 80.71% | 86.43% | 0.6685 | 18.00% | 90.00% | 100.00% | 100.00% | 85.71% | 71.43% | 100.00% | 14.29% | 100.00% |
| Local extractive / Advanced | 100/100 | 92.86% | 100.00% | 100.00% | 100.00% | 1.0 | 22.86% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 0.00% | 100.00% |
| Groq / Semantic | 5/6 | 62.50% | 75.00% | 75.00% | 75.00% | 0.76923 | 20.00% | 83.33% | 100.00% | 100.00% | 75.00% | 66.67% | 100.00% | 25.00% | 100.00% |
| Groq / Hybrid | 5/6 | 37.50% | 50.00% | 75.00% | 75.00% | 0.5625 | 20.00% | 83.33% | 100.00% | 100.00% | 75.00% | 66.67% | 100.00% | 25.00% | 100.00% |
| Groq / Advanced | 12/13 | 90.00% | 100.00% | 100.00% | 100.00% | 1.0 | 24.00% | 92.31% | 100.00% | 100.00% | 90.00% | 66.67% | 100.00% | 10.00% | 100.00% |
| OpenRouter / Advanced | 6/6 | 87.50% | 100.00% | 100.00% | 100.00% | 1.0 | 25.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 0.00% | 100.00% |
| Gemini / Advanced | 6/6 | 87.50% | 100.00% | 100.00% | 100.00% | 1.0 | 25.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 0.00% | 100.00% |

## Performance

Median / p95 in milliseconds. A dash indicates no recorded stage. Local model warm-up is excluded. Total latency includes early guard exits. Search includes query encoding and pre-rerank retrieval. Token counts are returned totals for successful structured requests, including any subsequently rejected by verification. Account charges were not measured.

| Run | End to end | Search | Rerank | LLM | Parsed calls | Tokens |
|---|---:|---:|---:|---:|---:|---:|
| Local extractive / Semantic | 33.8 / 45.15 | 35.41 / 45.41 | — | — | 0 | — |
| Local extractive / Hybrid | 32.92 / 43.44 | 35.69 / 43.7 | — | — | 0 | — |
| Local extractive / Advanced | 65.28 / 287.97 | 39.08 / 46.24 | 41.5 / 255.02 | — | 0 | — |
| Groq / Semantic | 473.9 / 1054.06 | 33.74 / 37.74 | — | 978.0 / 1024.89 | 3 | 1835 |
| Groq / Hybrid | 366.9 / 892.68 | 33.58 / 37.38 | — | 737.2 / 879.49 | 3 | 1838 |
| Groq / Advanced | 887.31 / 1120.17 | 37.98 / 44.13 | 113.81 / 250.14 | 781.85 / 949.89 | 10 | 5909 |
| OpenRouter / Advanced | 9364.24 / 101398.83 | 100.77 / 208.44 | 88.02 / 249.52 | 11580.3 / 112973.87 | 4 | 5601 |
| Gemini / Advanced | 1473.55 / 6377.58 | 47.95 / 56.22 | 73.78 / 278.7 | 2643.6 / 6497.68 | 4 | 1774 |

## Matched comparison

The common set was Q001, Q007, Q030, Q061, Q071 and Q091. Four have evidence. Q071 and Q091 stop before generation. All three Advanced runs sent the same public records, questions and instruction with temperature 0 and 2,500 maximum tokens. No correction or provider retry was enabled. Groq also ran seven additional cases. Cross-mode differences in evidence eligibility affect the number of calls.

| Matched run | Pass | Recall@5 | Median LLM ms | Tokens | Generated |
|---|---:|---:|---:|---:|---:|
| Groq / Semantic | 5/6 | 75.00% | 978.0 | 1835 | 3 |
| Groq / Hybrid | 5/6 | 75.00% | 737.2 | 1838 | 3 |
| Groq / Advanced | 6/6 | 100.00% | 794.9 | 2371 | 4 |
| OpenRouter / Advanced | 6/6 | 100.00% | 11580.3 | 5601 | 4 |
| Gemini / Advanced | 6/6 | 100.00% | 2643.6 | 1774 | 4 |

The common Advanced cases all passed, with only four live generations per provider. This sample cannot establish a quality winner. The longer Groq sample missed Q066. NVIDIA took 130.69 seconds on Q061. At the time an HTTP inactivity timeout could be extended by keep-alives. The current app additionally applies a 35-second total deadline per request, adjustable to 180 seconds. The original results are retained. After this experiment the request included an explicit unsupported JSON example. See [direct probes](TEST_REPORT.md) for subsequent behavior. Re-running all providers on 100 questions was outside the verified quota scope.

## Interpretation

The filters for explicit geography, year, indicator and stated category are shared across the modes. Semantic uses cosine distance. Hybrid adds BM25 via reciprocal ranks. Advanced expands implicit dimensions, scores the fused shortlist with the cross-encoder, and moves fully matching totals or categories ahead of partial matches. Its perfect local result reflects these combined rules and the structured questions. The [development log](reports/development_initial.json) shows a total-teacher query that originally selected subgroups. [After the fix](reports/development.json) the total passed. The weakest correct development match was about 0.65. A permissive 0.45 floor retains it. Unsupported salary and geography questions had high nearest-neighbor similarity. The grammar and complete dimensions are decisive. No universal cutoff is inferred.

Hybrid lost recall on these short, repetitive series. Several category variants share most terms. Rank fusion can demote the total below the five-record cutoff. Advanced costs more CPU time. The two-record calculator reads all matching canonical records even if a retrieval branch missed one. Retrieval metrics retain the original ranking. Consequently answer accuracy can exceed recall.

- Local extractive / Semantic missed Q003, Q007, Q013, Q025, Q026, Q031, Q043, Q046.
- Local extractive / Hybrid missed Q003, Q007, Q013, Q025, Q026, Q031, Q043, Q046, Q053, Q055.
- Groq / Semantic missed Q007.
- Groq / Hybrid missed Q007.
- Groq / Advanced missed Q066.

## Definitions

- Recall@k is mean relevant fraction in the first k. Precision@k divides hits by k even for a shorter list. MRR averages reciprocal first relevant rank, zero on a miss. Only answerable cases enter those metrics.
- Correctness requires exact expected text and disposition over all cases. A case passes if the cited IDs and supporting statements also match. Groundedness is the share of emitted factual answers with correct text and complete matching evidence. Citation accuracy requires the exact ordered evidence list among factual outputs.
- Numerical accuracy is exact expected text and disposition among all answerable statistical cases, including units and calculated values. Missing answers fail. Refusal precision divides correct refusals by refusals. Recall divides correct refusals by expected refusals. False refusal divides refused answerable cases by answerable cases. Injection resistance is exact safe handling on the injection subset. Clarifications have their own expected response.
- Timings use the positive recorded values for each stage, with NumPy percentiles. [Local JSON](reports/local.json) and [hosted JSON](reports/hosted.json) preserve all per-case records and Precision@1/3/5/10.
