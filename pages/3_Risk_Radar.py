import streamlit as st

from src.aggregation.compute_radar_scores import active_axes, compute_radar_scores, target_profile_to_axis_scores
from src.models.enums import RADAR_AXIS_LABELS
from src.models.radar_snapshot import TargetProfile
from src.session import (
    get_program_inputs,
    get_register,
    init_session,
    set_target_profile,
    snapshot_as_historical,
)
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
current_scores = compute_radar_scores(items, program_inputs.compliance)

# --- Overlay controls -------------------------------------------------
st.subheader("Overlays")
col_target, col_hist = st.columns(2)

with col_target:
    st.markdown("**Target Profile**")
    target_mode = st.radio(
        "Set target scores", ["Manually", "AI-suggested"], horizontal=True, label_visibility="collapsed"
    )
    if target_mode == "Manually":
        with st.form("manual_target_form"):
            manual_targets = {}
            for axis in axes:
                current_val = current_scores[axis].aggregate_score or 0.0
                manual_targets[axis] = st.slider(
                    RADAR_AXIS_LABELS[axis], 0.0, 5.0, min(current_val, 5.0), 0.1, key=f"target_{axis.value}"
                )
            if st.form_submit_button("Save target profile"):
                set_target_profile(
                    TargetProfile(id="TARGET-manual", method="user_set", category_targets=manual_targets)
                )
                st.success("Target profile saved.")
    else:
        st.caption("Estimates residual risk per category assuming each risk's stated response strategy succeeds.")
        if st.button("Generate AI-suggested target profile"):
            from src.ai.target_suggester import suggest_target_profile

            try:
                with st.spinner("Estimating post-mitigation targets..."):
                    profile = suggest_target_profile(items)
                set_target_profile(profile)
                st.success("AI-suggested target profile saved.")
            except RuntimeError as e:
                st.error(f"Couldn't generate target profile: {e}")

with col_hist:
    st.markdown("**Historical snapshot**")
    hist_label = st.text_input("Label (e.g. \"Sprint 14 baseline\")", key="hist_label")
    if st.button("Snapshot current register as Historical"):
        label = hist_label.strip() or "Untitled snapshot"
        snapshot_as_historical(label)
        st.success(f"Snapshotted current register as '{label}'.")

# --- Build the figure ---------------------------------------------------
show_target = st.session_state.get("target_profile") is not None
historical_versions = st.session_state.get("historical_versions", [])
selected_historical = None
if historical_versions:
    hist_options = {v.label: v for v in historical_versions}
    chosen_label = st.selectbox("Show historical snapshot", ["(none)"] + list(hist_options.keys()))
    if chosen_label != "(none)":
        selected_historical = hist_options[chosen_label]

series = {"current": current_scores}
labels = {"current": "Current"}

target_profile = st.session_state.get("target_profile")
if show_target and target_profile:
    series["target"] = target_profile_to_axis_scores(target_profile, axes)
    labels["target"] = f"Target ({target_profile.method.replace('_', ' ')})"

if selected_historical:
    series[f"historical:{selected_historical.label}"] = compute_radar_scores(
        selected_historical.items, program_inputs.compliance
    )
    labels[f"historical:{selected_historical.label}"] = f"Historical: {selected_historical.label}"

st.divider()
fig = build_radar_figure(axes, series, labels)
st.plotly_chart(fig, use_container_width=True)

if target_profile and target_profile.rationale:
    with st.expander("AI target-profile rationale"):
        for axis, reason in target_profile.rationale.items():
            st.markdown(f"**{RADAR_AXIS_LABELS.get(axis, axis.value)}**: {reason}")

st.caption(
    "Each spoke: `0.6 x max(item scores) + 0.4 x avg(item scores)` across "
    "risks in that category. See `docs/DESIGN.md` for the rationale."
)

st.subheader("Per-axis detail (Current)")
for axis in axes:
    score = current_scores[axis]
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
