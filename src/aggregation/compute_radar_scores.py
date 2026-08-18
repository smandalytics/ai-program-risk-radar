"""Pure aggregation logic turning a risk register into radar axis scores.

Correctness-critical: this is the function that turns individual P x I risk
scores into the single number plotted per radar spoke. See docs/DESIGN.md
for the rationale - this is a sum of item scores per axis, matching PMI's
Risk Breakdown Structure (RBS) "concentration" metric (Hillson), not an
average or a max/average blend.
"""

from src.models.enums import ALL_AXES, RiskAxis
from src.models.radar_snapshot import AxisScore
from src.models.risk_register import RiskRegisterItem


def active_axes() -> list[RiskAxis]:
    """All 8 axes. Which ones actually render on a given radar is decided
    by the user's axis selection + context-sufficiency gate (app.py), not
    by a hidden per-axis flag."""
    return list(ALL_AXES)


def compute_axis_score(items: list[RiskRegisterItem]) -> AxisScore:
    if not items:
        return AxisScore(aggregate_score=None, item_count=0)

    scores = [item.risk_score for item in items]
    hottest = max(items, key=lambda i: i.risk_score)

    return AxisScore(
        aggregate_score=round(sum(scores), 3),
        hottest_risk_id=hottest.id,
        hottest_risk_score=hottest.risk_score,
        item_count=len(items),
    )


def compute_radar_scores(items: list[RiskRegisterItem]) -> dict[RiskAxis, AxisScore]:
    """Group register items by axis and compute one AxisScore per axis.

    Axes with zero tagged items get AxisScore(aggregate_score=None) -
    "no data" - distinct from an axis that genuinely scores 0.
    """
    by_axis: dict[RiskAxis, list[RiskRegisterItem]] = {}
    for item in items:
        by_axis.setdefault(item.axis, []).append(item)

    return {axis: compute_axis_score(by_axis.get(axis, [])) for axis in active_axes()}


def axis_has_sufficient_context(axis: RiskAxis, scores: dict[RiskAxis, AxisScore]) -> bool:
    """An axis has 'enough context' once at least one risk is tagged to
    it. Drives the axis-selection gate in app.py: a user can only include
    an axis on the radar once this is true (or they supply a risk to make
    it true)."""
    score = scores.get(axis)
    return score is not None and score.item_count > 0
