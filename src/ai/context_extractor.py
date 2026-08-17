"""Stage 1: retrieval-grounded extraction of ProjectContext from
uploaded program documents. See docs/DESIGN.md.

Design note: rather than one LLM call per ProjectContext field group (which
the plan's per-field retrieval targeting could imply), this runs one
targeted, artifact_type-filtered retrieval per field group, pools the
resulting chunks, and makes a single extraction call over that pooled,
deduplicated context. This keeps token cost bounded (retrieval is still
targeted, not a raw document dump) without paying for 6+ separate API
calls on every generation.
"""

from src.ai.client import call_structured
from src.ai.prompt_builder import INJECTION_GUARDRAIL, delimit_chunks
from src.config import LLMConfig
from src.models.enums import ArtifactType
from src.models.project_context import ProjectContext
from src.rag.retriever import HybridRetriever

SYSTEM_PROMPT = f"""You are a PM analyst extracting structured project \
context from raw Agile software program documents.

Extract ONLY what is present in the supplied document content - do not \
invent objectives, baselines, risks, or constraints that aren't stated or \
clearly implied. If a field has no supporting content, leave it empty \
(empty list or null) rather than guessing.

{INJECTION_GUARDRAIL}"""

# (field group, retrieval query, artifact types to search)
_FIELD_QUERIES: list[tuple[str, list[ArtifactType]]] = [
    ("program objectives, high-level scope, assumptions, constraints, key stakeholders, success criteria",
     [ArtifactType.CHARTER]),
    ("scope baseline, work breakdown structure, requirements", [ArtifactType.SCOPE_PLAN]),
    ("schedule baseline, milestones, roadmap, sprint cadence", [ArtifactType.SCHEDULE_PLAN]),
    ("cost baseline, budget, funding", [ArtifactType.COST_PLAN]),
    ("historical risks, past incidents, lessons learned", [ArtifactType.LESSONS_LEARNED]),
    ("organizational policies, risk thresholds, risk tolerance, standard templates", [ArtifactType.OPA]),
    ("market conditions, regulatory climate, organizational culture, tooling constraints", [ArtifactType.EEF]),
]


def extract_context(retriever: HybridRetriever) -> ProjectContext:
    if retriever.is_empty:
        return ProjectContext()

    all_retrieved = []
    source_artifacts: set[str] = set()
    for query, artifact_types in _FIELD_QUERIES:
        for artifact_type in artifact_types:
            results = retriever.retrieve(query, artifact_type=artifact_type, top_k=5)
            all_retrieved.extend(results)
            source_artifacts.update(r.chunk.source_artifact for r in results)

    # Dedupe while preserving order (a chunk can be retrieved by more than
    # one field query).
    seen: set[str] = set()
    deduped = []
    for r in all_retrieved:
        if r.chunk.id not in seen:
            seen.add(r.chunk.id)
            deduped.append(r)

    if not deduped:
        return ProjectContext()

    user_prompt = (
        "Extract a ProjectContext from the following retrieved document "
        f"excerpts:\n\n{delimit_chunks(deduped)}"
    )

    context = call_structured(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_model=ProjectContext,
        temperature=LLMConfig.report_temperature,
    )
    context.source_artifacts = sorted(source_artifacts)
    return context
