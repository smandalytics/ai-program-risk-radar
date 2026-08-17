import streamlit as st

from src.aggregation.compute_radar_scores import active_axes, compute_radar_scores
from src.sample_data.sample_programs import mock_risk_register, sample_program_inputs
from src.viz.radar_chart import build_radar_figure

st.set_page_config(page_title="AI Program Risk Radar", page_icon="🎯", layout="wide")

st.title("AI Program Risk Radar")
st.caption(
    "Generate a PMP-style risk register for an Agile software program, "
    "and view it as a multi-axis risk radar."
)

st.info(
    "Scaffold build: this page currently renders a **mock** risk register "
    "to validate the deploy pipeline and the aggregation/visualization "
    "layer. Quick Parameters input, document upload, and real AI "
    "generation land in later phases (see docs/DESIGN.md).",
    icon="🚧",
)

sample_inputs = sample_program_inputs()
items = mock_risk_register()

st.subheader(f"Sample program: {sample_inputs.program_name}")
st.caption(sample_inputs.narrative_context)

scores = compute_radar_scores(items, sample_inputs.compliance)
axes = active_axes(sample_inputs.compliance)
fig = build_radar_figure(axes, {"current": scores})
st.plotly_chart(fig, use_container_width=True)

with st.expander("Mock risk register (read-only preview)"):
    st.dataframe(
        [
            {
                "ID": item.id,
                "Category": item.category.value,
                "Cause → Event → Effect": item.description.as_statement(),
                "Probability %": item.probability_pct,
                "Impact": item.impact,
                "Risk Score": item.risk_score,
                "Proximity": item.proximity.value,
                "Response": item.response_strategy.value,
                "Status": item.status.value,
            }
            for item in items
        ],
        use_container_width=True,
        hide_index=True,
    )
