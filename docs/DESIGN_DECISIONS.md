# Design decisions and interview notes

### Why reshape the CSV files?

A row represents one April date with up to 999 series. Embedding a whole row loses dimensions through truncation and makes citations ambiguous. A cell with its full header and date gives the retriever a coherent record and makes an answer auditable.

### Why keep Decimal and the original string?

National enrolment for 2017-18 includes fractional estimates. Integer casting would destroy information. Decimal preserves the value for calculation and the original string remains available for inspection. A blank is excluded and zero is indexed.

### Why combine keyword and vector search?

MiniLM helps with paraphrases. BM25 preserves tokens such as GER and precise survey years. Their score scales differ. RRF uses ranks and avoids a hand-tuned conversion. In this corpus, repeated phrases sometimes worsened rank fusion. The actual baseline comparison is in the evaluation report.

### Why apply rules alongside the cross-encoder?

An MS MARCO relevance score can favor a related subgroup when the question asks for an overall count. Typed dimensions ensure category compatibility. Independent development examples motivated explicit total handling. Reranking adds latency, so users can select Hybrid or Semantic.

### Why use retrieval for arithmetic?

A nearest-neighbor list can omit one operand. Exact slice lookup over the same normalized records establishes the complete set. The LLM extracts the evidence and Python calculates the result. This is why a figure can be reproduced directly from its two citations.

### What does the LLM contribute?

It assesses supplied context and returns a structured answer with evidence. The application validates the response and controls final formatting. It can reject fluent prose that is factually equivalent. The local extractor provides a reproducible control and supports offline use. All hosted paths have been exercised independently.

### Why local storage?

The corpus fits a laptop. Persistent cosine search, JSON reconstruction of BM25 and lazy CPU models avoid running a separate service. A new generation can be validated before replacing the active manifest. Runtime indexes are rebuilt locally from source files instead of packaging user uploads or database internals.
