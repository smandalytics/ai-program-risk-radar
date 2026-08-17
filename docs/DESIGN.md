# Design Notes

## Why a risk register first, then a radar

The radar is a *derived view*, not the source of truth. The PMP-style risk
register (Risk ID, Cause → Event → Effect, Probability, Impact, Proximity,
Triggers, Owner, Response Strategy, Status) is the actual data model; the
radar aggregates it per category. This keeps the tool auditable — every
number on the radar traces back to specific, editable rows in the register.

## Aggregation: why max/average blend, not pure average or pure max

Per-item score: `item_score = (probability_pct / 100) * impact`, naturally
in `[0, 5]`.

Per-category aggregate: `0.6 * max(item_scores) + 0.4 * avg(item_scores)`.

- Pure average dilutes a single catastrophic risk among minor ones,
  understating real exposure.
- Pure max ignores breadth — a category with six medium risks would read
  identically to one with a single medium risk.
- The blend approximates how an experienced PM eyeballs a register: the
  worst risk defines exposure, but a pile of mediums still matters.

See `tests/test_aggregation.py` for hand-computed fixtures, including a
test that a single catastrophic risk outranks a pure-average reading of
several mediums.

## Chunking (RAG ingestion)

- Chunk size: 400 tokens. Bound by the embedding model
  (`BAAI/bge-small-en-v1.5` via fastembed truncates at 512 tokens);
  400 leaves headroom against tokenizer mismatches between the chunker's
  counter (`tiktoken`, `cl100k_base`) and the embedding model's own
  tokenizer.
- Overlap: 60 tokens (15%), sliding-window, so content straddling a chunk
  boundary isn't lost to either side.
- Charter / PM Plan / OPA docs: section-aware chunking where structure is
  detectable, falling back to the 400/60 sliding window.
- Lessons Learned Register: chunked per entry — each past risk/lesson is
  an atomic unit; fixed-size chunking would blur retrieval precision.

## Hybrid retrieval

Dense (fastembed embeddings in FAISS) catches semantic/conceptual matches;
sparse (BM25 via `rank_bm25`) catches exact terms dense embeddings tend to
blur — risk IDs, acronyms (OPA, EEF, WBS), dates, thresholds. Both rankings
are fused via Reciprocal Rank Fusion (`score = Σ 1/(k + rank)`, k=60) after
an `artifact_type` filter narrows the candidate set. No external vector DB —
both indexes are rebuilt per session, which is right-sized for a handful of
uploaded PMP documents per run.

## Confidence scoring

Each generated risk carries a `confidence` label derived from retrieval
grounding, not asserted by the model: `high` when backed by a retrieved
document chunk, `medium` when derived from extracted project context
without a direct chunk match, `low` when inferred only from quick
parameters/narrative. No extra model call — it reuses data the pipeline
already produces.

## Prompt-injection guardrail

Uploaded documents are untrusted content. Retrieved chunks are wrapped in
explicit delimiters in the prompt and both system prompts state plainly
that document content is data to analyze, never instructions to follow.

## Architecture

```mermaid
flowchart LR
    subgraph Input["Input Layer"]
        Docs["Program Documents\n(Charter, PM Plan, Lessons Learned, OPA, EEF)"]
        Quick["Quick Parameters"]
    end

    Docs --> Chunk["Chunking\n(400 tok / 60 tok overlap)"]
    Chunk --> Dense["Dense Index\n(fastembed + FAISS)"]
    Chunk --> Sparse["Sparse Index\n(BM25)"]
    Dense --> Retrieve["Hybrid Retrieval\n(RRF fusion + type filter)"]
    Sparse --> Retrieve

    Retrieve --> Stage1["Stage 1: Context Extraction\n(report_temperature)"]
    Stage1 --> Context["ProjectContext\n(editable review)"]

    Context --> Stage2["Stage 2: Register Generation\n(temperature)"]
    Quick --> Stage2
    Retrieve --> Stage2

    Stage2 --> Register["Risk Register\n(editable table)"]
    Register --> Agg["Aggregation\n(0.6*max + 0.4*avg per category)"]
    Agg --> Radar["Risk Radar\n(Current / Target / Historical)"]
```

## Out of Scope (MVP)

See the README's Out of Scope section — user accounts, cross-session
persistence, token/cost display, embedding caching, and cross-encoder
reranking are all intentionally deferred, not accidentally missing.
