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


def init_session() -> None:
    st.session_state.setdefault("program_inputs", ProgramInputs())
    st.session_state.setdefault("project_context", ProjectContext())
    st.session_state.setdefault("register", [])  # list[RiskRegisterItem]
    st.session_state.setdefault("historical_versions", [])  # list[RiskRegisterVersion]
    st.session_state.setdefault("target_profile", None)  # TargetProfile | None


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
