import streamlit as st

from src.aggregation.compute_radar_scores import active_axes, compute_radar_scores
from src.models.enums import RADAR_AXIS_LABELS
from src.session import get_program_inputs, get_register, init_session
from src.viz.radar_chart import build_radar_figure

st.set_page_config(page_title="Risk Radar", page_icon="🎯", layout="wide")
init_session()

st.title("Risk Radar")

items = get_register()
program_inputs = get_program_inputs()

if not items:
    st.warning(
        "No risks in the register yet. Add some on the **Risk Register** "
        "page, or load the sample program from the home page.",
        icon="⚠️",
    )
    st.stop()

axes = active_axes(program_inputs.compliance)
scores = compute_radar_scores(items, program_inputs.compliance)

fig = build_radar_figure(axes, {"current": scores})
st.plotly_chart(fig, use_container_width=True)

st.caption(
    "Each spoke: `0.6 x max(item scores) + 0.4 x avg(item scores)` across "
    "risks in that category. See `docs/DESIGN.md` for the rationale. "
    "Target/Historical overlays land in a later phase."
)

st.subheader("Per-axis detail")
for axis in axes:
    score = scores[axis]
    label = RADAR_AXIS_LABELS[axis]
    if score.aggregate_score is None:
        st.markdown(f"**{label}** — no risks tagged to this category yet.")
        continue
    hottest = next((i for i in items if i.id == score.hottest_risk_id), None)
    hottest_desc = hottest.description.as_statement() if hottest else ""
    st.markdown(
        f"**{label}** — score **{score.aggregate_score:.2f}** / 5, "
        f"{score.item_count} risk(s). Hottest: `{score.hottest_risk_id}` "
        f"({score.hottest_risk_score:.2f}) — {hottest_desc}"
    )
