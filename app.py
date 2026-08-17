import streamlit as st

from src.models.program_inputs import (
    AgileInputs,
    BudgetInputs,
    ComplianceInputs,
    DependencyInputs,
    ProgramInputs,
    ScopeInputs,
    StakeholderInputs,
    TeamInputs,
)
from src.sample_data.sample_programs import mock_risk_register, sample_program_inputs
from src.session import (
    generation_limit_reached,
    get_program_inputs,
    get_project_context,
    get_register,
    get_retriever,
    increment_generation_count,
    init_session,
    set_program_inputs,
    set_register,
)

st.set_page_config(page_title="AI Program Risk Radar", page_icon="🎯", layout="wide")
init_session()

st.title("AI Program Risk Radar")
st.caption(
    "Generate a PMP-style risk register for an Agile software program, "
    "and view it as a multi-axis risk radar."
)

st.info(
    "Fill in Quick Parameters below (or load the sample program), "
    "optionally add source documents on the **Extracted Context** page, "
    "then click **Generate Risk Register (AI)**. AI generation needs "
    "`OPENROUTER_API_KEY` set — see `.streamlit/secrets.toml.example`.",
    icon="🎯",
)

col1, col2 = st.columns([3, 1])
with col2:
    st.markdown("&nbsp;")
    if st.button("Try a sample program", use_container_width=True):
        set_program_inputs(sample_program_inputs())
        set_register(mock_risk_register())
        st.success("Loaded sample program + register. See the Risk Register and Risk Radar pages.")

st.subheader("Quick Parameters")
current = get_program_inputs()

with st.form("quick_parameters_form"):
    program_name = st.text_input("Program name", value=current.program_name)

    st.markdown("**Team**")
    t1, t2, t3, t4 = st.columns(4)
    team_size = t1.number_input("Team size", min_value=1, value=current.team.size)
    seniority_mix = t2.text_input("Seniority mix", value=current.team.seniority_mix or "")
    new_members = t3.number_input("New team members", min_value=0, value=current.team.new_team_members)
    distributed = t4.checkbox("Distributed team", value=current.team.distributed_team)

    st.markdown("**Agile delivery**")
    a1, a2, a3 = st.columns(3)
    sprint_len = a1.number_input("Sprint length (weeks)", min_value=1, value=current.agile.sprint_length_weeks)
    velocity_trend = a2.selectbox(
        "Velocity trend", ["stable", "improving", "declining", "volatile"],
        index=["stable", "improving", "declining", "volatile"].index(current.agile.velocity_trend),
    )
    sprints_completed = a3.number_input(
        "Sprints completed", min_value=0, value=current.agile.sprints_completed or 0
    )

    st.markdown("**Scope**")
    s1, s2 = st.columns(2)
    req_stability = s1.selectbox(
        "Requirements stability", ["stable", "evolving", "highly_volatile"],
        index=["stable", "evolving", "highly_volatile"].index(current.scope.requirements_stability),
    )
    backlog_maturity = s2.selectbox(
        "Backlog maturity", ["well_groomed", "partially_groomed", "immature"],
        index=["well_groomed", "partially_groomed", "immature"].index(current.scope.backlog_maturity),
    )

    st.markdown("**Dependencies**")
    d1, d2 = st.columns(2)
    external_teams = d1.number_input("External teams depended on", min_value=0, value=current.dependencies.external_teams)
    third_party = d2.number_input("Third-party integrations", min_value=0, value=current.dependencies.third_party_integrations)

    st.markdown("**Budget**")
    b1, b2, b3 = st.columns(3)
    total_budget = b1.number_input("Total budget (USD)", min_value=0.0, value=current.budget.total_budget_usd or 0.0)
    budget_consumed = b2.slider("Budget consumed (%)", 0, 100, int(current.budget.budget_consumed_pct or 0))
    funding_model = b3.selectbox(
        "Funding model", ["fixed", "time_and_materials", "phased"],
        index=["fixed", "time_and_materials", "phased"].index(current.budget.funding_model or "fixed"),
    )

    st.markdown("**Compliance** (leave blank if not a regulated program)")
    regulatory_context = st.text_input(
        "Regulatory context (comma-separated, e.g. PCI-DSS, GDPR)",
        value=", ".join(current.compliance.regulatory_context),
    )

    st.markdown("**Stakeholders**")
    st1, st2 = st.columns(2)
    sponsor_engagement = st1.selectbox(
        "Executive sponsor engagement", ["high", "medium", "low"],
        index=["high", "medium", "low"].index(current.stakeholders.executive_sponsor_engagement or "medium"),
    )
    stakeholder_alignment = st2.selectbox(
        "Stakeholder alignment", ["aligned", "mixed", "conflicted"],
        index=["aligned", "mixed", "conflicted"].index(current.stakeholders.stakeholder_alignment or "aligned"),
    )

    narrative = st.text_area("Narrative context (optional)", value=current.narrative_context, height=100)

    submitted = st.form_submit_button("Save Quick Parameters")

if submitted:
    set_program_inputs(
        ProgramInputs(
            program_name=program_name,
            team=TeamInputs(
                size=team_size, seniority_mix=seniority_mix or None,
                new_team_members=new_members, distributed_team=distributed,
            ),
            agile=AgileInputs(
                sprint_length_weeks=sprint_len, velocity_trend=velocity_trend,
                sprints_completed=sprints_completed or None,
            ),
            scope=ScopeInputs(requirements_stability=req_stability, backlog_maturity=backlog_maturity),
            dependencies=DependencyInputs(external_teams=external_teams, third_party_integrations=third_party),
            budget=BudgetInputs(
                total_budget_usd=total_budget or None, budget_consumed_pct=budget_consumed,
                funding_model=funding_model,
            ),
            compliance=ComplianceInputs(
                regulatory_context=[c.strip() for c in regulatory_context.split(",") if c.strip()]
            ),
            stakeholders=StakeholderInputs(
                executive_sponsor_engagement=sponsor_engagement, stakeholder_alignment=stakeholder_alignment
            ),
            narrative_context=narrative,
        )
    )
    st.success("Quick Parameters saved. Head to the Risk Register page to add risks.")

st.divider()
st.subheader("Generate Risk Register (AI)")

retriever = get_retriever()
project_context = get_project_context()
doc_note = (
    f"grounded in {len(project_context.source_artifacts)} source document(s)"
    if project_context.source_artifacts
    else "no source documents processed yet — see the Extracted Context page — will rely on Quick Parameters only"
)
st.caption(f"Will generate from the saved Quick Parameters, {doc_note}.")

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
            items = generate_register(get_program_inputs(), project_context, retriever)
        set_register(items)
        increment_generation_count()
        st.success(f"Generated {len(items)} risks. See the Risk Register and Risk Radar pages.")
    except RuntimeError as e:
        st.error(
            f"Couldn't generate: {e}\n\n"
            "In the meantime, you can still add risks by hand on the Risk Register page."
        )

st.divider()
register_count = len(get_register())
st.caption(
    f"Current register: **{register_count}** risk{'s' if register_count != 1 else ''}. "
    "Use the **Risk Register** page (sidebar) to add/edit risks, and **Risk Radar** to view the aggregated radar."
)
