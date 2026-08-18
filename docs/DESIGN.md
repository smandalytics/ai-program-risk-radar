# Design Notes

## Why a risk register first, then a radar

The radar is a *derived view*, not the source of truth. The PMP-style risk
register (Risk ID, Cause → Event → Effect, Probability, Impact, Proximity,
Triggers, Owner, Response Strategy, Status) is the actual data model; the
radar aggregates it per risk axis. This keeps the tool auditable — every
number on the radar traces back to specific, editable rows in the register
(see the Risk Radar section's "Per-axis detail" for the full breakdown).

## Aggregation: sum of item scores, not an average

Per-item score: `item_score = (probability_pct / 100) * impact`, naturally
in `[0, 5]`.

Per-axis aggregate: `sum(item_scores)` for every risk tagged to that axis.

This matches PMI's documented practice for rolling up multiple risks within
one Risk Breakdown Structure (RBS) category — per PMI's own guidance on the
RBS, "concentration of risks within the RBS areas can be assessed by
comparing the total risk score for those risks within each area," which
gives a more meaningful read than a simple count. Two things this rules out:

- **Plain average** dilutes a single catastrophic risk among minor ones on
  the same axis, understating real exposure (see
  `test_sum_does_not_dilute_a_catastrophic_risk_the_way_pure_average_would`
  in `tests/test_aggregation.py`).
- **A single "worst risk" score** ignores breadth — an axis with six
  concurrent medium risks legitimately represents more total exposure than
  one with a single risk of similar severity, and sum reflects that (see
  `test_concentration_of_risks_can_outweigh_a_single_severe_risk`).

Because sum is unbounded (an axis with several risks routinely exceeds the
5.0 ceiling of a single item score), the radar's radial axis is no longer a
fixed `[0, 5]` — `build_radar_figure` scales it to the peak value actually
being plotted, across every series in the chart (see
`src/viz/radar_chart.py::_radial_max`).

An earlier version of this tool used a `0.6 * max + 0.4 * avg` blend instead
of sum. That was a self-invented heuristic, not a documented PMI practice —
it kept axes bounded at 5 for a fixed-scale radar, but had no standards
backing. Sum is what PMI's RBS methodology actually specifies, so this tool
now uses that instead and lets the chart's scale adapt.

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
PMP documents per run.

## Confidence scoring

Each generated risk carries a `confidence` label derived from retrieval
grounding, not asserted by the model: `high` when backed by a retrieved
document chunk, `medium` when derived from extracted project context
without a direct chunk match, `low` when inferred only from quick
parameters/narrative. No extra model call — it reuses data the pipeline
already produces.

## Prompt-injection guardrail

Program documents are untrusted content. Retrieved chunks are wrapped in
explicit delimiters in the prompt and both system prompts state plainly
that document content is data to analyze, never instructions to follow.

## Architecture

```mermaid
flowchart LR
    subgraph Input["Input Layer"]
        Folder["Local Folder\n(Charter, PM Plan, Lessons Learned, OPA, EEF)"]
        Paste["Pasted Text (optional)"]
    end

    Folder --> Classify["AI Classification\n(-> artifact type)"]
    Paste --> Classify
    Classify --> Chunk["Chunking\n(400 tok / 60 tok overlap)"]
    Chunk --> Dense["Dense Index\n(fastembed + FAISS)"]
    Chunk --> Sparse["Sparse Index\n(BM25)"]
    Dense --> Retrieve["Hybrid Retrieval\n(RRF fusion + type filter)"]
    Sparse --> Retrieve

    Retrieve --> Stage1["Stage 1: Context Extraction\n(report_temperature)"]
    Stage1 --> Context["ProjectContext\n(editable review)"]

    Context --> Stage2["Stage 2: Register Generation\n(temperature)"]
    Retrieve --> Stage2

    Stage2 --> Register["Risk Register\n(editable table, Approve/Reject gate)"]
    Register --> Agg["Aggregation\n(sum of item scores per axis - PMI RBS concentration)"]
    Agg --> Radar["Risk Radar\n(Current / Historical, auto-scaled axis)"]
```

## Out of Scope (MVP)

See the README's Out of Scope section — user accounts, cross-session
persistence, token/cost display, embedding caching, and cross-encoder
reranking are all intentionally deferred, not accidentally missing.
