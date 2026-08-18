import uuid

import streamlit as st

from src.ai.context_extractor import extract_context
from src.aggregation.compute_radar_scores import (
    active_axes,
    apply_axis_overrides,
    axis_has_sufficient_context,
    compute_radar_scores,
    target_profile_to_axis_scores,
)
from src.ingestion.document_processor import input_richness, process_artifact_inputs
from src.models.enums import (
    RADAR_AXIS_LABELS,
    ArtifactType,
    Confidence,
    Proximity,
    ResponseStrategy,
    RiskCategory,
    RiskStatus,
)
from src.models.project_context import ProjectContext
from src.models.radar_snapshot import TargetProfile
from src.models.risk_register import RiskDescription, RiskRegisterItem
from src.rag.retriever import HybridRetriever
from src.sample_data.sample_programs import mock_risk_register, sample_documents
from src.session import (
    clear_axis_override,
    documents_are_processed,
    generation_limit_reached,
    get_axis_overrides,
    get_project_context,
    get_register,
    get_register_source,
    get_register_status,
    get_retriever,
    get_selected_axes,
    import_historical_version,
    increment_generation_count,
    init_session,
    is_radar_generated,
    mark_documents_processed,
    mark_radar_generated,
    replace_register,
    set_axis_override,
    set_project_context,
    set_register_status,
    set_retriever,
    set_selected_axes,
    set_target_profile,
    snapshot_as_historical,
    update_register,
)
from src.ui_helpers import from_editor_rows, parse_register_csv, register_to_csv, to_editor_rows
from src.viz.radar_chart import build_radar_figure

st.set_page_config(page_title="AI Program Risk Radar", page_icon="🎯", layout="wide")
init_session()

st.title("AI Program Risk Radar")
st.caption(
    "Upload program documents, generate a PMP-style risk register, "
    "review and approve it, then view it as a multi-axis risk radar."
)
st.info(
    "**Program Documents → Generate Risk Register → Approve/Reject → Risk Radar.** "
    "Each step unlocks the next. AI generation needs `OPENROUTER_API_KEY` set — "
    "see `.streamlit/secrets.toml.example`.",
    icon="🎯",
)

ARTIFACT_SECTIONS = [
    (ArtifactType.CHARTER, "Project/Program Charter",
     "Objectives, high-level scope, assumptions, constraints, key stakeholders, success criteria."),
    (ArtifactType.SCOPE_PLAN, "Scope Management Plan / Scope Baseline", "WBS, requirements document."),
    (ArtifactType.SCHEDULE_PLAN, "Schedule Management Plan / Schedule Baseline", "Roadmap, milestones, sprint cadence."),
    (ArtifactType.COST_PLAN, "Cost Management Plan / Cost Baseline", "Budget."),
    (ArtifactType.LESSONS_LEARNED, "Historical Lessons Learned Register",
     "Past risks/issues from prior similar programs — mined for recurring patterns."),
    (ArtifactType.OPA, "Organizational Process Assets", "Risk categories/templates, thresholds, response policies."),
    (ArtifactType.EEF, "Enterprise Environmental Factors", "Market conditions, regulatory climate, org culture, tooling."),
]


def _process_documents(uploaded_files: dict, pasted_text: dict) -> None:
    chunks = process_artifact_inputs(uploaded_files, pasted_text)
    if not chunks:
        st.warning("No document content supplied — nothing to index.")
        mark_documents_processed()
        return

    retriever = HybridRetriever()
    with st.spinner(f"Indexing {len(chunks)} chunk(s) (dense + sparse)..."):
        retriever.build(chunks)
    set_retriever(retriever, len(chunks))
    st.success(f"Indexed {len(chunks)} chunk(s). {input_richness(len(chunks))}")

    try:
        with st.spinner("Extracting project context from retrieved document evidence..."):
            context = extract_context(retriever)
        set_project_context(context)
        st.success("Context extracted — review and edit below before generating the risk register.")
    except RuntimeError as e:
        st.error(
            f"Couldn't run context extraction: {e}\n\n"
            "Documents were still indexed for retrieval — this step just needs "
            "`OPENROUTER_API_KEY` to be set."
        )
    mark_documents_processed()


# --- "Try a sample program" — pre-fills Section 1 and auto-runs processing
if st.button("Try a sample program"):
    docs = sample_documents()
    for artifact_type, text in docs.items():
        st.session_state[f"paste_{artifact_type.value}"] = text
    _process_documents(uploaded_files={}, pasted_text=docs)

st.divider()

# ============================================================
# Section 1 — Program Documents
# ============================================================
st.header("1. Program Documents")
st.caption("Upload or paste PMP-standard artifacts to ground the generated risk register in real program documentation.")

uploaded_files: dict[ArtifactType, list] = {}
pasted_text: dict[ArtifactType, str] = {}

for artifact_type, title, hint in ARTIFACT_SECTIONS:
    with st.expander(title):
        st.caption(hint)
        uploaded_files[artifact_type] = st.file_uploader(
            "Upload (PDF, DOCX, or TXT)", type=["pdf", "docx", "txt"],
            accept_multiple_files=True, key=f"upload_{artifact_type.value}",
        )
        pasted_text[artifact_type] = st.text_area(
            "...or paste text directly", height=100, key=f"paste_{artifact_type.value}",
        )

if st.button("Process Documents", type="primary"):
    _process_documents(uploaded_files, pasted_text)

# ============================================================
# Section 2 — Extracted Context
# ============================================================
if documents_are_processed():
    st.divider()
    st.header("2. Extracted Context")

    retriever = get_retriever()
    context = get_project_context()

    if retriever is not None and not retriever.is_empty:
        st.caption(f"Indexed from: {', '.join(context.source_artifacts) or 'documents processed above'}")
    else:
        st.caption("No documents were indexed — generation below will rely on whatever the register alone provides.")

    with st.form("context_review_form"):
        objectives = st.text_area("Objectives (one per line)", value="\n".join(context.objectives), height=80)
        high_level_scope = st.text_area("High-level scope", value=context.high_level_scope, height=80)
        assumptions = st.text_area("Assumptions (one per line)", value="\n".join(context.assumptions), height=80)
        constraints = st.text_area("Constraints (one per line)", value="\n".join(context.constraints), height=80)
        key_stakeholders = st.text_area("Key stakeholders (one per line)", value="\n".join(context.key_stakeholders), height=80)
        success_criteria = st.text_area("Success criteria (one per line)", value="\n".join(context.success_criteria), height=80)
        scope_baseline = st.text_area("Scope baseline summary", value=context.scope_baseline_summary or "", height=80)
        schedule_baseline = st.text_area("Schedule baseline summary", value=context.schedule_baseline_summary or "", height=80)
        cost_baseline = st.text_area("Cost baseline summary", value=context.cost_baseline_summary or "", height=80)
        historical_risks = st.text_area("Historical risks (one per line)", value="\n".join(context.historical_risks), height=100)
        org_constraints = st.text_area("Organizational constraints (one per line)", value="\n".join(context.org_constraints), height=80)
        environmental_factors = st.text_area("Environmental factors (one per line)", value="\n".join(context.environmental_factors), height=80)

        if st.form_submit_button("Save edits"):
            context = ProjectContext(
                objectives=[l for l in objectives.splitlines() if l.strip()],
                high_level_scope=high_level_scope,
                assumptions=[l for l in assumptions.splitlines() if l.strip()],
                constraints=[l for l in constraints.splitlines() if l.strip()],
                key_stakeholders=[l for l in key_stakeholders.splitlines() if l.strip()],
                success_criteria=[l for l in success_criteria.splitlines() if l.strip()],
                scope_baseline_summary=scope_baseline or None,
                schedule_baseline_summary=schedule_baseline or None,
                cost_baseline_summary=cost_baseline or None,
                historical_risks=[l for l in historical_risks.splitlines() if l.strip()],
                org_constraints=[l for l in org_constraints.splitlines() if l.strip()],
                environmental_factors=[l for l in environmental_factors.splitlines() if l.strip()],
                source_artifacts=context.source_artifacts,
            )
            set_project_context(context)
            st.success("Saved.")

    if generation_limit_reached():
        st.warning(
            "This session has reached its generation limit for the shared demo API key. "
            "Add your own `OPENROUTER_API_KEY` to generate more.",
            icon="🛑",
        )
    elif st.button("Generate Risk Register (AI)", type="primary"):
        from src.ai.generator import generate_register

        try:
            with st.spinner("Generating risk register..."):
                items = generate_register(get_project_context(), retriever)
            replace_register(items, source="ai")
            increment_generation_count()
            st.success(f"Generated {len(items)} risks. Review and approve/reject below.")
        except RuntimeError as e:
            st.error(f"Couldn't generate: {e}")

# ============================================================
# Section 3 — Risk Register + Approve/Reject gate
# ============================================================
if get_register_status() != "none" or get_register():
    st.divider()
    st.header("3. Risk Register")

    status = get_register_status()
    source = get_register_source()
    if status == "ai_pending_review":
        st.caption("AI-generated — review below, then Approve or Reject.")
    elif source == "manual":
        st.caption("Manually built/imported register.")

    items = get_register()
    rows = to_editor_rows(items)

    edited = st.data_editor(
        rows,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "ID": st.column_config.TextColumn(disabled=True, help="Auto-assigned for new rows"),
            "Category": st.column_config.SelectboxColumn(options=[c.value for c in RiskCategory], required=True),
            "Probability %": st.column_config.NumberColumn(min_value=0, max_value=100, step=1),
            "Impact (1-5)": st.column_config.NumberColumn(min_value=1, max_value=5, step=1),
            "Risk Score": st.column_config.NumberColumn(disabled=True, help="Computed: (Probability/100) x Impact"),
            "Proximity": st.column_config.SelectboxColumn(options=[p.value for p in Proximity], required=True),
            "Response Strategy": st.column_config.SelectboxColumn(options=[r.value for r in ResponseStrategy], required=True),
            "Status": st.column_config.SelectboxColumn(options=[s.value for s in RiskStatus], required=True),
            "Confidence": st.column_config.SelectboxColumn(options=[c.value for c in Confidence], required=True),
        },
        key="register_editor",
    )

    col_save, col_export, col_import, col_example = st.columns(4)
    with col_save:
        if st.button("Save changes", type="primary"):
            try:
                update_register(from_editor_rows(edited))
                st.success(f"Saved {len(edited)} row(s).")
            except (ValueError, KeyError) as e:
                st.error(f"Couldn't save — check Category/Proximity/Response Strategy values: {e}")
    with col_export:
        st.download_button(
            "Download as CSV", data=register_to_csv(rows), file_name="risk_register.csv",
            mime="text/csv", disabled=not rows,
        )
    with col_import:
        csv_file = st.file_uploader("Import CSV", type=["csv"], key="register_csv_upload", label_visibility="collapsed")
        if csv_file is not None and st.button("Replace with CSV"):
            try:
                parsed_rows = parse_register_csv(csv_file)
                replace_register(from_editor_rows(parsed_rows), source="manual")
                st.success(f"Imported {len(parsed_rows)} row(s) from CSV.")
                st.rerun()
            except (ValueError, KeyError) as e:
                st.error(f"Couldn't import CSV: {e}")
    with col_example:
        if st.button("Load example register"):
            replace_register(mock_risk_register(), source="manual")
            st.rerun()

    st.divider()
    if status == "ai_pending_review":
        col_approve, col_reject = st.columns(2)
        with col_approve:
            if st.button("✅ Approve Register", type="primary", use_container_width=True):
                set_register_status("approved")
                st.rerun()
        with col_reject:
            if st.button("❌ Reject — edit manually", use_container_width=True):
                set_register_status("none")
                st.info("Rows are still here, editable — remove/edit/add as needed, then Finalize below.")
                st.rerun()
    elif status == "none" and items:
        if st.button("Finalize Register", type="primary"):
            set_register_status("approved")
            st.rerun()
    elif status == "approved":
        st.success("Register approved — see Risk Radar below.")
        if st.button("Undo approval / keep editing"):
            set_register_status("none")
            st.rerun()

# ============================================================
# Section 4 — Risk Radar
# ============================================================
if get_register_status() == "approved":
    st.divider()
    st.header("4. Risk Radar")

    items = get_register()
    computed_all = compute_radar_scores(items)
    all_axes = active_axes()

    st.subheader("Select axes to include")
    selected = get_selected_axes()
    if not selected:
        selected = {a for a in all_axes if axis_has_sufficient_context(a, computed_all)}

    cols = st.columns(4)
    new_selection = set()
    for i, axis in enumerate(all_axes):
        with cols[i % 4]:
            checked = st.checkbox(RADAR_AXIS_LABELS[axis], value=axis in selected, key=f"axis_select_{axis.value}")
            if checked:
                new_selection.add(axis)
    set_selected_axes(new_selection)
    selected = new_selection

    insufficient = sorted(
        (a for a in selected if not axis_has_sufficient_context(a, computed_all)),
        key=lambda a: RADAR_AXIS_LABELS[a],
    )

    if insufficient:
        st.warning(
            "Some selected axes have no risks tagged to them yet. Add a risk for each, "
            "or deselect it, before generating the radar.",
            icon="⚠️",
        )
        for axis in insufficient:
            with st.expander(f"⚠️ {RADAR_AXIS_LABELS[axis]} — no risks tagged yet", expanded=True):
                with st.form(f"quick_add_{axis.value}"):
                    qa_cause = st.text_input("Cause", key=f"qa_cause_{axis.value}")
                    qa_event = st.text_input("Event", key=f"qa_event_{axis.value}")
                    qa_effect = st.text_input("Effect", key=f"qa_effect_{axis.value}")
                    qa_c1, qa_c2, qa_c3, qa_c4 = st.columns(4)
                    qa_prob = qa_c1.slider("Probability %", 0, 100, 50, key=f"qa_prob_{axis.value}")
                    qa_impact = qa_c2.slider("Impact (1-5)", 1, 5, 3, key=f"qa_impact_{axis.value}")
                    qa_prox = qa_c3.selectbox("Proximity", [p.value for p in Proximity], key=f"qa_prox_{axis.value}")
                    qa_resp = qa_c4.selectbox("Response", [r.value for r in ResponseStrategy], key=f"qa_resp_{axis.value}")
                    if st.form_submit_button("Add this risk"):
                        if not qa_event:
                            st.error("Event is required.")
                        else:
                            new_item = RiskRegisterItem(
                                id=f"RISK-{uuid.uuid4().hex[:6].upper()}",
                                description=RiskDescription(cause=qa_cause, event=qa_event, effect=qa_effect),
                                category=axis,
                                probability_pct=qa_prob,
                                impact=qa_impact,
                                proximity=Proximity(qa_prox),
                                response_strategy=ResponseStrategy(qa_resp),
                                confidence=Confidence.LOW,
                            )
                            update_register(items + [new_item])
                            st.success(f"Added a risk for {RADAR_AXIS_LABELS[axis]}.")
                            st.rerun()
                if st.button("Deselect this axis instead", key=f"deselect_{axis.value}"):
                    set_selected_axes(get_selected_axes() - {axis})
                    st.rerun()

    can_generate = not insufficient and bool(selected)
    if st.button("Generate Risk Radar", type="primary", disabled=not can_generate):
        mark_radar_generated()

    if is_radar_generated() and selected and not insufficient:
        axes = sorted(selected, key=lambda a: RADAR_AXIS_LABELS[a])
        computed = compute_radar_scores(items)
        overridden = apply_axis_overrides(computed, get_axis_overrides())

        col_chart, col_values = st.columns([3, 1])

        with col_chart:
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
                            current_val = overridden[axis].aggregate_score or 0.0
                            manual_targets[axis] = st.slider(
                                RADAR_AXIS_LABELS[axis], 0.0, 5.0, min(current_val, 5.0), 0.1, key=f"target_{axis.value}"
                            )
                        if st.form_submit_button("Save target profile"):
                            set_target_profile(
                                TargetProfile(id="TARGET-manual", method="user_set", category_targets=manual_targets)
                            )
                            st.success("Target profile saved.")
                else:
                    st.caption("Estimates residual risk per category assuming each risk's response strategy succeeds.")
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
                st.markdown("**Historical**")
                hist_label = st.text_input("Label", key="hist_label", placeholder="e.g. Sprint 14 baseline")
                if st.button("Snapshot current register as Historical"):
                    label = hist_label.strip() or "Untitled snapshot"
                    snapshot_as_historical(label)
                    st.success(f"Snapshotted current register as '{label}'.")
                hist_csv = st.file_uploader(
                    "...or upload a historical register (CSV)", type=["csv"], key="hist_csv_upload"
                )
                if hist_csv is not None and st.button("Import as Historical"):
                    try:
                        hist_rows = parse_register_csv(hist_csv)
                        hist_items = from_editor_rows(hist_rows)
                        label = hist_label.strip() or "Imported historical register"
                        import_historical_version(label, hist_items)
                        st.success(f"Imported historical register as '{label}'.")
                    except (ValueError, KeyError) as e:
                        st.error(f"Couldn't import historical CSV: {e}")

            historical_versions = st.session_state.get("historical_versions", [])
            selected_historical = None
            if historical_versions:
                hist_options = {v.label: v for v in historical_versions}
                chosen_label = st.selectbox("Show historical snapshot", ["(none)"] + list(hist_options.keys()))
                if chosen_label != "(none)":
                    selected_historical = hist_options[chosen_label]

            series = {"current": overridden}
            labels = {"current": "Current"}
            target_profile = st.session_state.get("target_profile")
            if target_profile:
                series["target"] = target_profile_to_axis_scores(target_profile, axes)
                labels["target"] = f"Target ({target_profile.method.replace('_', ' ')})"
            if selected_historical:
                series[f"historical:{selected_historical.label}"] = compute_radar_scores(selected_historical.items)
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
                "risks in that category, unless overridden. See `docs/DESIGN.md`."
            )

            st.subheader("Per-axis detail")
            for axis in axes:
                score = overridden[axis]
                label = RADAR_AXIS_LABELS[axis]
                if score.aggregate_score is None:
                    st.markdown(f"**{label}** — no data.")
                    continue
                hottest = next((i for i in items if i.id == score.hottest_risk_id), None)
                hottest_desc = hottest.description.as_statement() if hottest else ""
                st.markdown(
                    f"**{label}** — score **{score.aggregate_score:.2f}** / 5, "
                    f"{score.item_count} risk(s)."
                    + (f" Hottest: `{score.hottest_risk_id}` ({score.hottest_risk_score:.2f}) — {hottest_desc}" if hottest else "")
                )

        with col_values:
            st.subheader("Accepted Values")
            st.caption("Edit to override the computed score. The radar updates live.")
            for axis in axes:
                current_val = overridden[axis].aggregate_score or 0.0
                new_val = st.number_input(
                    RADAR_AXIS_LABELS[axis], min_value=0.0, max_value=5.0, value=float(current_val), step=0.1,
                    key=f"accepted_value_{axis.value}",
                )
                if new_val != (overridden[axis].aggregate_score or 0.0):
                    set_axis_override(axis, new_val)
                    st.rerun()
                if axis in get_axis_overrides():
                    if st.button("↺ Reset", key=f"reset_{axis.value}"):
                        clear_axis_override(axis)
                        # The number_input widget holds its own state under
                        # this key once instantiated, independent of the
                        # `value=` default - clear it too, or the widget
                        # would keep showing (and immediately re-applying)
                        # the stale overridden value on the next rerun.
                        st.session_state.pop(f"accepted_value_{axis.value}", None)
                        st.rerun()
