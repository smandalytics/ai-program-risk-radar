"""Conversions between RiskRegisterItem objects and the flat dict rows
st.data_editor needs (it can't edit nested Pydantic models directly), plus
the CSV import/export boundary built on top of those same row-dicts."""

import csv
import io
import uuid

from src.models.enums import RADAR_AXIS_LABELS, Confidence, Proximity, ResponseStrategy, RiskStatus, parse_risk_axis
from src.models.risk_register import RiskDescription, RiskRegisterItem

CSV_COLUMNS = [
    "ID", "Risk Axis", "Cause", "Event", "Effect", "Probability %", "Impact (1-5)",
    "Risk Score", "Proximity", "Triggers", "Owner", "Response Strategy", "Status",
]
REQUIRED_CSV_COLUMNS = {"Risk Axis", "Event"}


def to_editor_rows(items: list[RiskRegisterItem]) -> list[dict]:
    return [
        {
            "ID": item.id,
            "Risk Axis": RADAR_AXIS_LABELS[item.axis],
            "Cause": item.description.cause,
            "Event": item.description.event,
            "Effect": item.description.effect,
            "Probability %": item.probability_pct,
            "Impact (1-5)": item.impact,
            "Risk Score": item.risk_score,
            "Proximity": item.proximity.value,
            "Triggers": "; ".join(item.triggers),
            "Owner": item.owner,
            "Response Strategy": item.response_strategy.value,
            "Status": item.status.value,
        }
        for item in items
    ]


def from_editor_rows(rows: list[dict]) -> list[RiskRegisterItem]:
    result = []
    for row in rows:
        # Skip fully-blank rows the editor adds for new-row entry.
        if not row.get("Risk Axis") or not row.get("Event"):
            continue
        row_id = row.get("ID") or f"RISK-{uuid.uuid4().hex[:6].upper()}"
        result.append(
            RiskRegisterItem(
                id=row_id,
                description=RiskDescription(
                    cause=row.get("Cause", ""),
                    event=row.get("Event", ""),
                    effect=row.get("Effect", ""),
                ),
                axis=parse_risk_axis(row["Risk Axis"]),
                probability_pct=float(row.get("Probability %", 0) or 0),
                impact=int(row.get("Impact (1-5)", 1) or 1),
                proximity=Proximity(row.get("Proximity", Proximity.MID_TERM.value)),
                triggers=[t.strip() for t in (row.get("Triggers") or "").split(";") if t.strip()],
                owner=row.get("Owner") or "Unassigned",
                response_strategy=ResponseStrategy(row.get("Response Strategy", ResponseStrategy.ACCEPT.value)),
                status=RiskStatus(row.get("Status", RiskStatus.OPEN.value)),
                confidence=Confidence(row.get("Confidence", Confidence.LOW.value)),
            )
        )
    return result


def register_to_csv(rows: list[dict]) -> str:
    if not rows:
        return ""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def parse_register_csv(uploaded_file) -> list[dict]:
    """Parses an uploaded CSV (same column shape as register_to_csv's
    export) into row-dicts ready for from_editor_rows(). Raises ValueError
    if the file doesn't look like a register export."""
    text = uploaded_file.getvalue().decode("utf-8-sig")  # -sig strips Excel's BOM
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)

    header = set(reader.fieldnames or [])
    missing = REQUIRED_CSV_COLUMNS - header
    if missing:
        raise ValueError(
            f"CSV is missing required column(s): {', '.join(sorted(missing))}. "
            f"Expected columns: {', '.join(CSV_COLUMNS)}."
        )
    return rows
