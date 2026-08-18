from src.aggregation.compute_radar_scores import (
    active_axes,
    axis_has_sufficient_context,
    compute_axis_score,
    compute_radar_scores,
)
from src.models.enums import (
    Confidence,
    Proximity,
    ResponseStrategy,
    RiskAxis,
    RiskStatus,
)
from src.models.risk_register import RiskDescription, RiskRegisterItem


def make_item(id_: str, axis: RiskAxis, probability_pct: float, impact: int) -> RiskRegisterItem:
    return RiskRegisterItem(
        id=id_,
        description=RiskDescription(cause="c", event="e", effect="f"),
        axis=axis,
        probability_pct=probability_pct,
        impact=impact,
        proximity=Proximity.NEAR_TERM,
        response_strategy=ResponseStrategy.MITIGATE,
        status=RiskStatus.OPEN,
        confidence=Confidence.LOW,
    )


def test_empty_axis_is_none_not_zero():
    score = compute_axis_score([])
    assert score.aggregate_score is None
    assert score.item_count == 0


def test_single_item_sum_equals_its_own_score():
    item = make_item("R-1", RiskAxis.BUDGET_COST, probability_pct=50, impact=4)
    # item_score = 0.5 * 4 = 2.0
    score = compute_axis_score([item])
    assert score.aggregate_score == 2.0
    assert score.hottest_risk_id == "R-1"
    assert score.item_count == 1


def test_sum_formula_hand_computed():
    # scores: 0.9*5=4.5, 0.2*2=0.4, 0.5*3=1.5 -> sum = 6.4
    items = [
        make_item("R-1", RiskAxis.TEAM_RESOURCING, probability_pct=90, impact=5),
        make_item("R-2", RiskAxis.TEAM_RESOURCING, probability_pct=20, impact=2),
        make_item("R-3", RiskAxis.TEAM_RESOURCING, probability_pct=50, impact=3),
    ]
    score = compute_axis_score(items)
    assert score.aggregate_score == round(4.5 + 0.4 + 1.5, 3)
    assert score.hottest_risk_id == "R-1"
    assert score.hottest_risk_score == 4.5


def test_concentration_of_risks_can_outweigh_a_single_severe_risk():
    # This is the deliberate behavior of sum (PMI's RBS "concentration"
    # metric): three real mediums (2.0 each = 6.0) legitimately represent
    # more total exposure than one severe risk (5.0) alone. Sum is meant to
    # reflect breadth, not just crown a single worst case - unlike the
    # max/avg blend this replaced.
    catastrophic = [make_item("R-1", RiskAxis.ENGINEERING_QUALITY, probability_pct=100, impact=5)]
    mediums = [
        make_item("R-2", RiskAxis.ENGINEERING_QUALITY, probability_pct=50, impact=4),
        make_item("R-3", RiskAxis.ENGINEERING_QUALITY, probability_pct=50, impact=4),
        make_item("R-4", RiskAxis.ENGINEERING_QUALITY, probability_pct=50, impact=4),
    ]
    catastrophic_score = compute_axis_score(catastrophic)
    medium_score = compute_axis_score(mediums)
    assert medium_score.aggregate_score > catastrophic_score.aggregate_score


def test_sum_does_not_dilute_a_catastrophic_risk_the_way_pure_average_would():
    # Sanity check on why sum beats pure average: a pure average of one 5.0
    # risk among two trivial ones would read as ~1.73, hiding how severe the
    # axis really is. Sum keeps that risk fully visible in the total.
    items = [
        make_item("R-1", RiskAxis.SCOPE_REQUIREMENTS, probability_pct=100, impact=5),  # 5.0
        make_item("R-2", RiskAxis.SCOPE_REQUIREMENTS, probability_pct=10, impact=1),  # 0.1
        make_item("R-3", RiskAxis.SCOPE_REQUIREMENTS, probability_pct=10, impact=1),  # 0.1
    ]
    score = compute_axis_score(items)
    pure_average = (5.0 + 0.1 + 0.1) / 3
    assert score.aggregate_score == 5.2
    assert score.aggregate_score > pure_average


def test_active_axes_returns_all_nine():
    axes = active_axes()
    assert len(axes) == 9
    assert RiskAxis.COMPLIANCE_REGULATORY in axes
    assert RiskAxis.OTHER in axes


def test_compute_radar_scores_covers_all_active_axes():
    items = [make_item("R-1", RiskAxis.BUDGET_COST, probability_pct=50, impact=3)]
    scores = compute_radar_scores(items)
    assert set(scores.keys()) == set(active_axes())
    assert scores[RiskAxis.BUDGET_COST].item_count == 1
    assert scores[RiskAxis.ENGINEERING_QUALITY].aggregate_score is None


def test_axis_has_sufficient_context_reflects_item_count():
    items = [make_item("R-1", RiskAxis.BUDGET_COST, probability_pct=50, impact=3)]
    scores = compute_radar_scores(items)
    assert axis_has_sufficient_context(RiskAxis.BUDGET_COST, scores) is True
    assert axis_has_sufficient_context(RiskAxis.ENGINEERING_QUALITY, scores) is False
