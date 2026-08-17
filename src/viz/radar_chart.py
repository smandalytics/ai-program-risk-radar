import plotly.graph_objects as go

from src.models.enums import RADAR_AXIS_LABELS, RiskCategory
from src.models.radar_snapshot import AxisScore

SERIES_COLORS = {
    "current": "#5B5FEF",
    "target": "#2FBF71",
    "historical": "#B0B3C6",
}


def _score_or_zero(scores: dict[RiskCategory, AxisScore], axis: RiskCategory) -> float:
    axis_score = scores.get(axis)
    if axis_score is None or axis_score.aggregate_score is None:
        return 0.0
    return axis_score.aggregate_score


def build_radar_figure(
    axes: list[RiskCategory],
    series: dict[str, dict[RiskCategory, AxisScore]],
    labels: dict[str, str] | None = None,
) -> go.Figure:
    """series: e.g. {"current": {...AxisScore per axis...}, "target": {...}}.
    Each key must be one of "current" / "target" / "historical:<label>".
    """
    fig = go.Figure()
    axis_labels = [RADAR_AXIS_LABELS[a] for a in axes]

    for series_key, scores in series.items():
        base_key = series_key.split(":")[0]
        display_label = (labels or {}).get(series_key, series_key.title())
        values = [_score_or_zero(scores, a) for a in axes]
        # close the polygon
        fig.add_trace(
            go.Scatterpolar(
                r=values + [values[0]],
                theta=axis_labels + [axis_labels[0]],
                name=display_label,
                fill="toself",
                opacity=0.5 if base_key == "historical" else 0.35,
                line=dict(color=SERIES_COLORS.get(base_key, "#888888")),
                hovertemplate="%{theta}: %{r:.2f}<extra>%{fullData.name}</extra>",
            )
        )

    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 5])),
        showlegend=True,
        margin=dict(l=40, r=40, t=40, b=40),
    )
    return fig
