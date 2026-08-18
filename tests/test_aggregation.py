from src.aggregation.compute_radar_scores import (
    active_axes,
    apply_axis_overrides,
    axis_has_sufficient_context,
    compute_axis_score,
    compute_radar_scores,
)
from src.models.enums import (
    Confidence,
    Proximity,
    ResponseStrategy,
    RiskCategory,
    RiskStatus,
)
from src.models.risk_register import RiskDescription, RiskRegisterItem


def make_item(id_: str, category: RiskCategory, probability_pct: float, impact: int) -> RiskRegisterItem:
    return RiskRegisterItem(
        id=id_,
        description=RiskDescription(cause="c", event="e", effect="f"),
        category=category,
        probability_pct=probability_pct,
        impact=impact,
        proximity=Proximity.NEAR_TERM,
        response_strategy=ResponseStrategy.MITIGATE,
        status=RiskStatus.OPEN,
        confidence=Confidence.LOW,
    )


def test_empty_category_is_none_not_zero():
    score = compute_axis_score([])
    assert score.aggregate_score is None
    assert score.item_count == 0


def test_single_item_blend_equals_its_own_score():
    # max == avg when there's only one item, so the blend collapses to item_score
    item = make_item("R-1", RiskCategory.BUDGET_COST, probability_pct=50, impact=4)
    # item_score = 0.5 * 4 = 2.0
    score = compute_axis_score([item])
    assert score.aggregate_score == 2.0
    assert score.hottest_risk_id == "R-1"
    assert score.item_count == 1


def test_blend_formula_hand_computed():
    # scores: 0.9*5=4.5, 0.2*2=0.4, 0.5*3=1.5
    items = [
        make_item("R-1", RiskCategory.TEAM_RESOURCING, probability_pct=90, impact=5),
        make_item("R-2", RiskCategory.TEAM_RESOURCING, probability_pct=20, impact=2),
        make_item("R-3", RiskCategory.TEAM_RESOURCING, probability_pct=50, impact=3),
    ]
    score = compute_axis_score(items)
    max_score = 4.5
    avg_score = (4.5 + 0.4 + 1.5) / 3
    expected = round(0.6 * max_score + 0.4 * avg_score, 3)
    assert score.aggregate_score == expected
    assert score.hottest_risk_id == "R-1"
    assert score.hottest_risk_score == 4.5


def test_one_catastrophic_risk_dominates_pile_of_mediums():
    # A single catastrophic risk (5.0) should score higher than a category
    # with three mediums (~2.0 each) and no catastrophic risk - this is the
    # whole point of the max/avg blend over a pure average.
    catastrophic = [make_item("R-1", RiskCategory.ENGINEERING_QUALITY, probability_pct=100, impact=5)]
    mediums = [
        make_item("R-2", RiskCategory.ENGINEERING_QUALITY, probability_pct=50, impact=4),
        make_item("R-3", RiskCategory.ENGINEERING_QUALITY, probability_pct=50, impact=4),
        make_item("R-4", RiskCategory.ENGINEERING_QUALITY, probability_pct=50, impact=4),
    ]
    catastrophic_score = compute_axis_score(catastrophic)
    medium_score = compute_axis_score(mediums)
    assert catastrophic_score.aggregate_score > medium_score.aggregate_score


def test_pure_average_would_understate_the_catastrophic_case():
    # Sanity check on the design rationale itself: pure average of one 5.0
    # risk among three lower ones would rank below a pile of mediums with
    # the same total probability mass - the blend must NOT do that.
    items = [
        make_item("R-1", RiskCategory.SCOPE_REQUIREMENTS, probability_pct=100, impact=5),  # 5.0
        make_item("R-2", RiskCategory.SCOPE_REQUIREMENTS, probability_pct=10, impact=1),  # 0.1
        make_item("R-3", RiskCategory.SCOPE_REQUIREMENTS, probability_pct=10, impact=1),  # 0.1
    ]
    score = compute_axis_score(items)
    pure_average = (5.0 + 0.1 + 0.1) / 3
    assert score.aggregate_score > pure_average


def test_active_axes_returns_all_nine():
    axes = active_axes()
    assert len(axes) == 9
    assert RiskCategory.COMPLIANCE_REGULATORY in axes
    assert RiskCategory.OTHER in axes


def test_compute_radar_scores_covers_all_active_axes():
    items = [make_item("R-1", RiskCategory.BUDGET_COST, probability_pct=50, impact=3)]
    scores = compute_radar_scores(items)
    assert set(scores.keys()) == set(active_axes())
    assert scores[RiskCategory.BUDGET_COST].item_count == 1
    assert scores[RiskCategory.ENGINEERING_QUALITY].aggregate_score is None


def test_apply_axis_overrides_replaces_only_targeted_axes():
    items = [make_item("R-1", RiskCategory.BUDGET_COST, probability_pct=50, impact=3)]
    scores = compute_radar_scores(items)
    overridden = apply_axis_overrides(scores, {RiskCategory.BUDGET_COST: 4.5})
    assert overridden[RiskCategory.BUDGET_COST].aggregate_score == 4.5
    for axis, score in scores.items():
        if axis != RiskCategory.BUDGET_COST:
            assert overridden[axis].aggregate_score == score.aggregate_score


def test_apply_axis_overrides_preserves_hottest_risk_metadata():
    items = [make_item("R-1", RiskCategory.BUDGET_COST, probability_pct=50, impact=3)]
    scores = compute_radar_scores(items)
    overridden = apply_axis_overrides(scores, {RiskCategory.BUDGET_COST: 4.5})
    assert overridden[RiskCategory.BUDGET_COST].hottest_risk_id == "R-1"
    assert overridden[RiskCategory.BUDGET_COST].item_count == 1


def test_apply_axis_overrides_empty_overrides_is_noop():
    items = [make_item("R-1", RiskCategory.BUDGET_COST, probability_pct=50, impact=3)]
    scores = compute_radar_scores(items)
    overridden = apply_axis_overrides(scores, {})
    assert overridden == scores


def test_axis_has_sufficient_context_reflects_item_count():
    items = [make_item("R-1", RiskCategory.BUDGET_COST, probability_pct=50, impact=3)]
    scores = compute_radar_scores(items)
    assert axis_has_sufficient_context(RiskCategory.BUDGET_COST, scores) is True
    assert axis_has_sufficient_context(RiskCategory.ENGINEERING_QUALITY, scores) is False
