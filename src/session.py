"""Shared Streamlit session_state helpers.

No persistence beyond one browser session, by design (see docs/DESIGN.md
Out of Scope) - there's no login system, so per-session state is the
right scope.
"""

import streamlit as st

from src.models.program_inputs import ProgramInputs
from src.models.project_context import ProjectContext
from src.models.radar_snapshot import TargetProfile
from src.models.risk_register import RiskRegisterItem, RiskRegisterVersion
from src.rag.retriever import HybridRetriever


def init_session() -> None:
    st.session_state.setdefault("program_inputs", ProgramInputs())
    st.session_state.setdefault("project_context", ProjectContext())
    st.session_state.setdefault("register", [])  # list[RiskRegisterItem]
    st.session_state.setdefault("historical_versions", [])  # list[RiskRegisterVersion]
    st.session_state.setdefault("target_profile", None)  # TargetProfile | None
    st.session_state.setdefault("retriever", None)  # HybridRetriever | None
    st.session_state.setdefault("chunk_count", 0)
    st.session_state.setdefault("generation_count", 0)


MAX_GENERATIONS_PER_SESSION = 10  # guardrail: this is a public demo sharing one API key


def get_generation_count() -> int:
    init_session()
    return st.session_state["generation_count"]


def increment_generation_count() -> None:
    init_session()
    st.session_state["generation_count"] += 1


def generation_limit_reached() -> bool:
    return get_generation_count() >= MAX_GENERATIONS_PER_SESSION


def get_retriever() -> "HybridRetriever | None":
    init_session()
    return st.session_state["retriever"]


def set_retriever(retriever: "HybridRetriever", chunk_count: int) -> None:
    st.session_state["retriever"] = retriever
    st.session_state["chunk_count"] = chunk_count


def get_project_context() -> ProjectContext:
    init_session()
    return st.session_state["project_context"]


def set_project_context(context: ProjectContext) -> None:
    st.session_state["project_context"] = context


def get_register() -> list[RiskRegisterItem]:
    init_session()
    return st.session_state["register"]


def set_register(items: list[RiskRegisterItem]) -> None:
    st.session_state["register"] = items


def get_program_inputs() -> ProgramInputs:
    init_session()
    return st.session_state["program_inputs"]


def set_program_inputs(inputs: ProgramInputs) -> None:
    st.session_state["program_inputs"] = inputs


def snapshot_as_historical(label: str) -> None:
    init_session()
    version = RiskRegisterVersion(
        id=f"HIST-{len(st.session_state['historical_versions']) + 1}",
        label=label,
        items=list(st.session_state["register"]),
    )
    st.session_state["historical_versions"].append(version)


def set_target_profile(target: TargetProfile) -> None:
    st.session_state["target_profile"] = target
