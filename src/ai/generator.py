"""Stage 2: risk register generation, grounded in retrieved document
evidence (primarily Lessons Learned) plus ProjectContext. See
docs/DESIGN.md.
"""

from src.ai.client import call_structured
from src.ai.generation_schema import GeneratedRegister
from src.ai.prompt_builder import INJECTION_GUARDRAIL, delimit_chunks
from src.aggregation.compute_radar_scores import active_axes
from src.config import LLMConfig
from src.models.enums import ArtifactType, Confidence, RiskCategory
from src.models.project_context import ProjectContext
from src.models.risk_register import RiskDescription, RiskRegisterItem
from src.rag.retriever import HybridRetriever

MIN_RISKS = 12
MAX_RISKS = 25

_CATEGORY_QUERIES: dict[RiskCategory, str] = {
    RiskCategory.ENGINEERING_QUALITY: "technical architecture risk, defects, tech debt, code quality issues",
    RiskCategory.DELIVERY_SCHEDULE: "schedule delays, missed milestones, velocity problems",
    RiskCategory.SCOPE_REQUIREMENTS: "scope creep, changing requirements, unclear requirements",
    RiskCategory.TEAM_RESOURCING: "team turnover, capacity shortfall, onboarding, burnout",
    RiskCategory.DEPENDENCIES_INTEGRATION: "third-party integration failures, cross-team dependency delays",
    RiskCategory.STAKEHOLDER_BUSINESS: "stakeholder misalignment, sponsor disengagement, priority changes",
    RiskCategory.BUDGET_COST: "budget overrun, cost overruns, funding issues",
    RiskCategory.COMPLIANCE_REGULATORY: "regulatory compliance risk, audit findings, legal requirements",
    # No entry for RiskCategory.OTHER - it's a genuine overflow bucket with
    # no natural topic to search for, so it's deliberately skipped in the
    # retrieval loop below rather than given a made-up generic query.
}

SYSTEM_PROMPT = f"""You are a PMP-certified risk analyst specializing in \
Agile software delivery programs. Produce a structured PMP-style risk \
register using rigorous, industry-standard practice - Cause -> Event -> \
Effect risk statements, calibrated probability/impact scoring, and PMBOK \
response strategies (avoid/mitigate/transfer/share/accept) - tailored \
specifically to Agile software engineering programs, not generic \
corporate PMO registers.

Generate between {MIN_RISKS} and {MAX_RISKS} risks. Cover every one of \
the 8 primary risk categories at least once - never leave a primary \
category with zero risks. The "other" category is different: it is a \
genuine overflow bucket, not a forced quota. Use "other" ONLY for a risk \
that genuinely does not fit any of the 8 primary categories - do not \
invent an "other" risk just to use the category, and it is completely \
fine for a register to contain zero "other" risks. Ground risks in the \
supplied project context and document evidence where possible; where a \
risk is grounded in a specific document_content chunk, cite that \
chunk's id in grounded_in_chunk_ids. Do not cite a chunk id unless that \
risk is genuinely drawn from it.

{INJECTION_GUARDRAIL}"""


def _format_project_context(context: ProjectContext) -> str:
    if context.is_empty:
        return "(no document-derived project context available)"
    lines = []
    if context.objectives:
        lines.append("Objectives: " + "; ".join(context.objectives))
    if context.high_level_scope:
        lines.append("Scope: " + context.high_level_scope)
    if context.assumptions:
        lines.append("Assumptions: " + "; ".join(context.assumptions))
    if context.constraints:
        lines.append("Constraints: " + "; ".join(context.constraints))
    if context.scope_baseline_summary:
        lines.append("Scope baseline: " + context.scope_baseline_summary)
    if context.schedule_baseline_summary:
        lines.append("Schedule baseline: " + context.schedule_baseline_summary)
    if context.cost_baseline_summary:
        lines.append("Cost baseline: " + context.cost_baseline_summary)
    if context.historical_risks:
        lines.append("Known historical risks: " + "; ".join(context.historical_risks))
    if context.org_constraints:
        lines.append("Organizational constraints: " + "; ".join(context.org_constraints))
    if context.environmental_factors:
        lines.append("Environmental factors: " + "; ".join(context.environmental_factors))
    return "\n".join(lines)


def generate_register(
    project_context: ProjectContext,
    retriever: HybridRetriever | None,
) -> list[RiskRegisterItem]:
    categories = active_axes()

    retrieved_chunks = []
    valid_chunk_ids: set[str] = set()
    if retriever is not None and not retriever.is_empty:
        seen: set[str] = set()
        for category in categories:
            query = _CATEGORY_QUERIES.get(category)
            if query is None:  # RiskCategory.OTHER - no natural topic to retrieve for
                continue
            for result in retriever.retrieve(query, artifact_type=ArtifactType.LESSONS_LEARNED, top_k=3):
                if result.chunk.id not in seen:
                    seen.add(result.chunk.id)
                    retrieved_chunks.append(result)
                    valid_chunk_ids.add(result.chunk.id)

    user_prompt = (
        f"Risk categories to cover (use these exact values): {[c.value for c in categories]}\n\n"
        f"--- Project context (from documents, if any) ---\n{_format_project_context(project_context)}\n\n"
        f"--- Retrieved historical evidence ---\n{delimit_chunks(retrieved_chunks)}"
    )

    generated = call_structured(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_model=GeneratedRegister,
        temperature=LLMConfig.temperature,
    )

    context_has_evidence = not project_context.is_empty

    items: list[RiskRegisterItem] = []
    for i, risk in enumerate(generated.risks, start=1):
        grounded_in = [cid for cid in risk.grounded_in_chunk_ids if cid in valid_chunk_ids]
        if grounded_in:
            confidence = Confidence.HIGH
        elif context_has_evidence:
            confidence = Confidence.MEDIUM
        else:
            confidence = Confidence.LOW

        items.append(
            RiskRegisterItem(
                id=f"RISK-{i:03d}",
                description=RiskDescription(cause=risk.cause, event=risk.event, effect=risk.effect),
                category=risk.category,
                probability_pct=risk.probability_pct,
                impact=risk.impact,
                proximity=risk.proximity,
                triggers=risk.triggers,
                owner=risk.owner,
                response_strategy=risk.response_strategy,
                ai_generated=True,
                grounded_in=grounded_in,
                confidence=confidence,
            )
        )
    return items
