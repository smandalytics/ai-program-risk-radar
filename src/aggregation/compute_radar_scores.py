"""Pure aggregation logic turning a risk register into radar axis scores.

Correctness-critical: this is the function that turns individual P x I risk
scores into the single number plotted per radar spoke. See docs/DESIGN.md
for the rationale behind the 0.6/0.4 max/average blend.
"""

from src.models.enums import ALL_AXES, RiskCategory
from src.models.radar_snapshot import AxisScore, TargetProfile
from src.models.risk_register import RiskRegisterItem

MAX_WEIGHT = 0.6
AVG_WEIGHT = 0.4


def active_axes() -> list[RiskCategory]:
    """All 8 axes. Which ones actually render on a given radar is decided
    by the user's axis selection + context-sufficiency gate (app.py), not
    by a hidden per-category flag."""
    return list(ALL_AXES)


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


def compute_radar_scores(items: list[RiskRegisterItem]) -> dict[RiskCategory, AxisScore]:
    """Group register items by category and compute one AxisScore per axis.

    Axes with zero tagged items get AxisScore(aggregate_score=None) -
    "no data" - distinct from a category that genuinely scores 0.
    """
    by_category: dict[RiskCategory, list[RiskRegisterItem]] = {}
    for item in items:
        by_category.setdefault(item.category, []).append(item)

    return {axis: compute_axis_score(by_category.get(axis, [])) for axis in active_axes()}


def axis_has_sufficient_context(axis: RiskCategory, scores: dict[RiskCategory, AxisScore]) -> bool:
    """An axis has 'enough context' once at least one risk is tagged to
    it. Drives the axis-selection gate in app.py: a user can only include
    an axis on the radar once this is true (or they supply a risk to make
    it true)."""
    score = scores.get(axis)
    return score is not None and score.item_count > 0


def apply_axis_overrides(
    scores: dict[RiskCategory, AxisScore],
    overrides: dict[RiskCategory, float],
) -> dict[RiskCategory, AxisScore]:
    """Returns a new scores dict where any axis present in `overrides` has
    its aggregate_score replaced by the override value, with
    hottest_risk_id/hottest_risk_score/item_count preserved from the
    computed value. Axes not in `overrides` pass through unchanged. Pure -
    does not mutate `scores`."""
    result = dict(scores)
    for axis, value in overrides.items():
        if axis in result:
            result[axis] = result[axis].model_copy(update={"aggregate_score": value})
        else:
            result[axis] = AxisScore(aggregate_score=value, item_count=0)
    return result


def target_profile_to_axis_scores(
    target: TargetProfile, axes: list[RiskCategory]
) -> dict[RiskCategory, AxisScore]:
    """Target profiles carry one number per category (no underlying
    register items), so item_count/hottest_risk are left unset."""
    return {
        axis: AxisScore(aggregate_score=target.category_targets.get(axis), item_count=0)
        for axis in axes
    }
