import csv
import io

import streamlit as st

from src.models.enums import Confidence, Proximity, ResponseStrategy, RiskCategory, RiskStatus
from src.session import get_register, init_session, set_register
from src.ui_helpers import from_editor_rows, to_editor_rows


def _to_csv(rows: list[dict]) -> str:
    if not rows:
        return ""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()

st.set_page_config(page_title="Risk Register", page_icon="📋", layout="wide")
init_session()

st.title("Risk Register")
st.caption(
    "Cause → Event → Effect, scored by Probability × Impact. Add rows "
    "directly, or generate them from documents/AI once those phases land."
)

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

col_save, col_export = st.columns([1, 1])
with col_save:
    if st.button("Save changes", type="primary"):
        try:
            set_register(from_editor_rows(edited))
            st.success(f"Saved {len(edited)} row(s). Check the Risk Radar page to see the updated radar.")
        except (ValueError, KeyError) as e:
            st.error(f"Couldn't save — check Category/Proximity/Response Strategy/Status values: {e}")
with col_export:
    st.download_button(
        "Download register as CSV",
        data=_to_csv(rows),
        file_name="risk_register.csv",
        mime="text/csv",
        disabled=not rows,
    )

st.caption(
    "Edits here don't auto-save — click **Save changes** to update the "
    "radar. Add a row with the `+` control at the bottom of the table."
)
