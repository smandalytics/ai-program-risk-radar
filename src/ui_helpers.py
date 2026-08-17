"""Conversions between RiskRegisterItem objects and the flat dict rows
st.data_editor needs (it can't edit nested Pydantic models directly)."""

import uuid

from src.models.enums import Confidence, Proximity, ResponseStrategy, RiskCategory, RiskStatus
from src.models.risk_register import RiskDescription, RiskRegisterItem


def to_editor_rows(items: list[RiskRegisterItem]) -> list[dict]:
    return [
        {
            "ID": item.id,
            "Category": item.category.value,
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
            "Confidence": item.confidence.value,
        }
        for item in items
    ]


def from_editor_rows(rows: list[dict]) -> list[RiskRegisterItem]:
    result = []
    for row in rows:
        # Skip fully-blank rows the editor adds for new-row entry.
        if not row.get("Category") or not row.get("Event"):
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
                category=RiskCategory(row["Category"]),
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
