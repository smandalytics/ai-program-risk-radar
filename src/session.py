"""Shared Streamlit session_state helpers.

No persistence beyond one browser session, by design (see docs/DESIGN.md
Out of Scope) - there's no login system, so per-session state is the
right scope.
"""

from typing import Literal

import streamlit as st

from src.models.enums import RiskCategory
from src.models.project_context import ProjectContext
from src.models.radar_snapshot import TargetProfile
from src.models.risk_register import RiskRegisterItem, RiskRegisterVersion
from src.rag.retriever import HybridRetriever

RegisterStatus = Literal["none", "ai_pending_review", "approved"]
RegisterSource = Literal["ai", "manual"]


def init_session() -> None:
    st.session_state.setdefault("documents_processed", False)
    st.session_state.setdefault("project_context", ProjectContext())
    st.session_state.setdefault("retriever", None)  # HybridRetriever | None
    st.session_state.setdefault("chunk_count", 0)
    st.session_state.setdefault("register", [])  # list[RiskRegisterItem]
    st.session_state.setdefault("register_status", "none")  # RegisterStatus
    st.session_state.setdefault("register_source", None)  # RegisterSource | None
    st.session_state.setdefault("axis_overrides", {})  # dict[RiskCategory, float]
    st.session_state.setdefault("selected_axes", set())  # set[RiskCategory]
    st.session_state.setdefault("radar_generated", False)
    st.session_state.setdefault("historical_versions", [])  # list[RiskRegisterVersion]
    st.session_state.setdefault("target_profile", None)  # TargetProfile | None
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


def mark_documents_processed() -> None:
    init_session()
    st.session_state["documents_processed"] = True


def documents_are_processed() -> bool:
    init_session()
    return st.session_state["documents_processed"]


def get_project_context() -> ProjectContext:
    init_session()
    return st.session_state["project_context"]


def set_project_context(context: ProjectContext) -> None:
    st.session_state["project_context"] = context


def get_register() -> list[RiskRegisterItem]:
    init_session()
    return st.session_state["register"]


def get_register_status() -> RegisterStatus:
    init_session()
    return st.session_state["register_status"]


def get_register_source() -> "RegisterSource | None":
    init_session()
    return st.session_state["register_source"]


def set_register_status(status: RegisterStatus) -> None:
    init_session()
    st.session_state["register_status"] = status


def replace_register(items: list[RiskRegisterItem], source: RegisterSource) -> None:
    """Full swap - a new AI generation, a CSV import, or the example
    register replacing whatever was there. Resets everything downstream
    of the register (approval status, axis overrides/selection, and the
    generated-radar flag) since none of that state is meaningful for data
    it wasn't computed from."""
    init_session()
    st.session_state["register"] = items
    st.session_state["register_source"] = source
    st.session_state["register_status"] = "ai_pending_review" if source == "ai" else "none"
    st.session_state["axis_overrides"] = {}
    st.session_state["selected_axes"] = set()
    st.session_state["radar_generated"] = False


def update_register(items: list[RiskRegisterItem]) -> None:
    """In-place edit of the same register (e.g. "Save changes" on the
    table, or the quick-add-risk form satisfying the axis-sufficiency
    gate) - preserves approval status, overrides, selection, and the
    generated-radar flag."""
    init_session()
    st.session_state["register"] = items


def get_axis_overrides() -> dict[RiskCategory, float]:
    init_session()
    return st.session_state["axis_overrides"]


def set_axis_override(axis: RiskCategory, value: float) -> None:
    init_session()
    st.session_state["axis_overrides"][axis] = value


def clear_axis_override(axis: RiskCategory) -> None:
    init_session()
    st.session_state["axis_overrides"].pop(axis, None)


def clear_all_axis_overrides() -> None:
    init_session()
    st.session_state["axis_overrides"] = {}


def get_selected_axes() -> set[RiskCategory]:
    init_session()
    return st.session_state["selected_axes"]


def set_selected_axes(axes: set[RiskCategory]) -> None:
    init_session()
    st.session_state["selected_axes"] = axes


def is_radar_generated() -> bool:
    init_session()
    return st.session_state["radar_generated"]


def mark_radar_generated() -> None:
    init_session()
    st.session_state["radar_generated"] = True


def snapshot_as_historical(label: str) -> None:
    init_session()
    version = RiskRegisterVersion(
        id=f"HIST-{len(st.session_state['historical_versions']) + 1}",
        label=label,
        items=list(st.session_state["register"]),
    )
    st.session_state["historical_versions"].append(version)


def import_historical_version(label: str, items: list[RiskRegisterItem]) -> None:
    """Same construction as snapshot_as_historical(), but sourced from an
    uploaded CSV rather than the live register - the only way to get a
    genuine prior-period baseline in a session-only tool with no
    persistence across visits."""
    init_session()
    version = RiskRegisterVersion(
        id=f"HIST-{len(st.session_state['historical_versions']) + 1}",
        label=label,
        items=items,
    )
    st.session_state["historical_versions"].append(version)


def set_target_profile(target: TargetProfile) -> None:
    st.session_state["target_profile"] = target
