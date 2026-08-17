import streamlit as st

from src.ai.context_extractor import extract_context
from src.ingestion.document_processor import input_richness, process_artifact_inputs
from src.models.enums import ArtifactType
from src.models.project_context import ProjectContext
from src.rag.retriever import HybridRetriever
from src.session import get_project_context, get_retriever, init_session, set_project_context, set_retriever

st.set_page_config(page_title="Program Documents", page_icon="📄", layout="wide")
init_session()

st.title("Program Documents")
st.caption(
    "Optional. Upload or paste PMP-standard artifacts to ground the "
    "generated risk register in real program documentation. All fields "
    "are optional — you can skip straight to the Risk Register page and "
    "work from Quick Parameters alone."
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
    chunks = process_artifact_inputs(uploaded_files, pasted_text)
    st.session_state["_last_chunk_count"] = len(chunks)

    if not chunks:
        st.warning("No document content supplied — nothing to index. This is fine; Quick Parameters alone still works.")
    else:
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
                "`OPENROUTER_API_KEY` to be set to call the extraction model."
            )

st.divider()
st.subheader("Extracted Context (review & edit)")

retriever = get_retriever()
context = get_project_context()

if retriever is None or retriever.is_empty:
    st.info("No documents processed yet. Upload/paste content above and click **Process Documents**.")
else:
    st.caption(f"Indexed from: {', '.join(context.source_artifacts) or 'documents processed above'}")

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
            set_project_context(
                ProjectContext(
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
            )
            st.success("Saved. This grounds the next Risk Register generation.")
