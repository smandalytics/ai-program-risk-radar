"""AI-suggested Target Profile: estimates residual risk exposure per
category after each item's stated response_strategy is executed. See
docs/DESIGN.md (Aggregation Math)."""

from datetime import datetime, timezone

from src.ai.client import call_structured
from src.ai.generation_schema import GeneratedTargetProfile
from src.ai.prompt_builder import INJECTION_GUARDRAIL
from src.config import LLMConfig
from src.models.enums import RiskCategory
from src.models.radar_snapshot import TargetProfile
from src.models.risk_register import RiskRegisterItem

SYSTEM_PROMPT = f"""You are a PMP-certified risk analyst. Given a risk \
register where each risk has a stated response strategy \
(avoid/mitigate/transfer/share/accept), estimate the RESIDUAL risk \
exposure per category after that response strategy is executed \
effectively - i.e. the target state the program should be aiming for, \
not its current state.

Score each category 0-5 using the same probability x impact logic as \
the current-state scoring, but applied to the post-mitigation estimate. \
A category where every risk is "accept" should target close to its \
current score (little change expected). A category where risks are \
"mitigate"/"avoid" should target meaningfully lower than current. \
Briefly justify each target.

{INJECTION_GUARDRAIL}"""


def _format_register_for_targets(items: list[RiskRegisterItem]) -> str:
    lines = []
    for item in items:
        lines.append(
            f"- [{item.category.value}] {item.description.as_statement()} "
            f"(current score {item.risk_score:.2f}, response: {item.response_strategy.value})"
        )
    return "\n".join(lines)


def suggest_target_profile(items: list[RiskRegisterItem]) -> TargetProfile:
    user_prompt = f"Risk register:\n{_format_register_for_targets(items)}"

    generated: GeneratedTargetProfile = call_structured(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_model=GeneratedTargetProfile,
        temperature=LLMConfig.report_temperature,
    )

    targets: dict[RiskCategory, float] = {}
    rationale: dict[RiskCategory, str] = {}
    for suggestion in generated.suggestions:
        targets[suggestion.category] = suggestion.target_score
        rationale[suggestion.category] = suggestion.rationale

    return TargetProfile(
        id=f"TARGET-{int(datetime.now(timezone.utc).timestamp())}",
        method="ai_suggested",
        category_targets=targets,
        rationale=rationale,
    )
