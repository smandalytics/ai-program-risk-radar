from src.models.enums import RiskAxis
from src.models.radar_snapshot import AxisScore
from src.viz.radar_chart import build_radar_figure


def test_axis_labels_include_current_series_item_count():
    axes = [RiskAxis.BUDGET_COST, RiskAxis.ENGINEERING_QUALITY]
    series = {
        "current": {
            RiskAxis.BUDGET_COST: AxisScore(aggregate_score=2.5, item_count=3),
            RiskAxis.ENGINEERING_QUALITY: AxisScore(aggregate_score=None, item_count=0),
        }
    }
    fig = build_radar_figure(axes, series)
    theta = fig.data[0].theta
    assert theta[0] == "Budget &<br>Cost (3)"
    assert theta[1] == "Engineering &<br>Technical Quality (0)"


def test_hover_customdata_reflects_per_series_item_count():
    axes = [RiskAxis.BUDGET_COST]
    series = {
        "current": {RiskAxis.BUDGET_COST: AxisScore(aggregate_score=2.5, item_count=3)},
        "historical:Sprint 6": {RiskAxis.BUDGET_COST: AxisScore(aggregate_score=1.0, item_count=1)},
    }
    labels = {"current": "Current", "historical:Sprint 6": "Historical: Sprint 6"}
    fig = build_radar_figure(axes, series, labels)
    by_name = {t.name: t for t in fig.data}
    # customdata is closed the same way r/theta are - [count, count] for a single axis.
    assert list(by_name["Current"].customdata) == [3, 3]
    assert list(by_name["Historical: Sprint 6"].customdata) == [1, 1]


def test_missing_current_series_defaults_labels_to_zero_count():
    axes = [RiskAxis.BUDGET_COST]
    series = {"historical:Sprint 6": {RiskAxis.BUDGET_COST: AxisScore(aggregate_score=1.0, item_count=5)}}
    fig = build_radar_figure(axes, series)
    assert fig.data[0].theta[0] == "Budget &<br>Cost (0)"


def test_radial_range_scales_past_five_for_high_sum_scores():
    # Sum-based axis scores are unbounded, unlike the old fixed-[0,5] scale -
    # a busy axis (many risks summed) must not get clipped off the chart.
    axes = [RiskAxis.BUDGET_COST]
    series = {"current": {RiskAxis.BUDGET_COST: AxisScore(aggregate_score=12.4, item_count=6)}}
    fig = build_radar_figure(axes, series)
    radial_range = fig.layout.polar.radialaxis.range
    assert radial_range[1] > 12.4


def test_radial_range_has_a_sane_floor_when_all_scores_are_zero():
    axes = [RiskAxis.BUDGET_COST]
    series = {"current": {RiskAxis.BUDGET_COST: AxisScore(aggregate_score=None, item_count=0)}}
    fig = build_radar_figure(axes, series)
    radial_range = fig.layout.polar.radialaxis.range
    assert radial_range[1] >= 1.0
