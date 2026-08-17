"""Pure aggregation logic turning a risk register into radar axis scores.

Correctness-critical: this is the function that turns individual P x I risk
scores into the single number plotted per radar spoke. See docs/DESIGN.md
for the rationale behind the 0.6/0.4 max/average blend.
"""

from src.models.enums import DEFAULT_AXES, RiskCategory
from src.models.program_inputs import ComplianceInputs
from src.models.radar_snapshot import AxisScore, TargetProfile
from src.models.risk_register import RiskRegisterItem

MAX_WEIGHT = 0.6
AVG_WEIGHT = 0.4


def active_axes(compliance: ComplianceInputs | None = None) -> list[RiskCategory]:
    """The 7 fixed axes, plus Compliance & Regulatory only when the program
    has regulatory context."""
    axes = list(DEFAULT_AXES)
    if compliance is not None and compliance.is_regulated:
        axes.append(RiskCategory.COMPLIANCE_REGULATORY)
    return axes


def compute_axis_score(items: list[RiskRegisterItem]) -> AxisScore:
    if not items:
        return AxisScore(aggregate_score=None, item_count=0)

    scores = [item.risk_score for item in items]
    hottest = max(items, key=lambda i: i.risk_score)

    aggregate = MAX_WEIGHT * max(scores) + AVG_WEIGHT * (sum(scores) / len(scores))

    return AxisScore(
        aggregate_score=round(aggregate, 3),
        hottest_risk_id=hottest.id,
        hottest_risk_score=hottest.risk_score,
        item_count=len(items),
    )


def compute_radar_scores(
    items: list[RiskRegisterItem],
    compliance: ComplianceInputs | None = None,
) -> dict[RiskCategory, AxisScore]:
    """Group register items by category and compute one AxisScore per axis.

    Axes with zero tagged items get AxisScore(aggregate_score=None) -
    "no data" - distinct from a category that genuinely scores 0.
    """
    by_category: dict[RiskCategory, list[RiskRegisterItem]] = {}
    for item in items:
        by_category.setdefault(item.category, []).append(item)

    return {
        axis: compute_axis_score(by_category.get(axis, []))
        for axis in active_axes(compliance)
    }


def target_profile_to_axis_scores(
    target: TargetProfile, axes: list[RiskCategory]
) -> dict[RiskCategory, AxisScore]:
    """Target profiles carry one number per category (no underlying
    register items), so item_count/hottest_risk are left unset."""
    return {
        axis: AxisScore(aggregate_score=target.category_targets.get(axis), item_count=0)
        for axis in axes
    }
