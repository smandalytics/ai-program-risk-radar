from enum import Enum


class RiskAxis(str, Enum):
    ENGINEERING_QUALITY = "engineering_quality"
    DELIVERY_SCHEDULE = "delivery_schedule"
    SCOPE_REQUIREMENTS = "scope_requirements"
    TEAM_RESOURCING = "team_resourcing"
    DEPENDENCIES_INTEGRATION = "dependencies_integration"
    STAKEHOLDER_BUSINESS = "stakeholder_business"
    BUDGET_COST = "budget_cost"
    COMPLIANCE_REGULATORY = "compliance_regulatory"
    OTHER = "other"  # genuine overflow bucket - not a forced quota, see generator.py


RADAR_AXIS_LABELS: dict[RiskAxis, str] = {
    RiskAxis.ENGINEERING_QUALITY: "Engineering & Technical Quality",
    RiskAxis.DELIVERY_SCHEDULE: "Delivery & Schedule Predictability",
    RiskAxis.SCOPE_REQUIREMENTS: "Scope & Requirements Volatility",
    RiskAxis.TEAM_RESOURCING: "Team & Resourcing",
    RiskAxis.DEPENDENCIES_INTEGRATION: "Dependencies & Integration",
    RiskAxis.STAKEHOLDER_BUSINESS: "Stakeholder & Business Alignment",
    RiskAxis.BUDGET_COST: "Budget & Cost",
    RiskAxis.COMPLIANCE_REGULATORY: "Compliance & Regulatory",
    RiskAxis.OTHER: "Other",
}

# Reverse lookup so the Risk Register table can display/accept the same
# human-readable axis names used on the radar ("Engineering & Technical
# Quality") instead of raw enum values ("engineering_quality") - showing
# different-looking strings for the same axis in the register vs. the radar
# was making it hard to visually match a register row to its radar spoke.
AXIS_LABEL_TO_RISK_AXIS: dict[str, RiskAxis] = {label: axis for axis, label in RADAR_AXIS_LABELS.items()}


def parse_risk_axis(value: str) -> RiskAxis:
    """Accepts either the human-readable label ("Budget & Cost") or the raw
    enum value ("budget_cost") - the register table and CSV export now use
    the label, but this keeps older CSVs (raw values) importable too."""
    if value in AXIS_LABEL_TO_RISK_AXIS:
        return AXIS_LABEL_TO_RISK_AXIS[value]
    return RiskAxis(value)


# All 9 axes are always selectable; which ones actually render is governed
# by the user's axis selection + context-sufficiency gate in app.py, not by
# a hidden per-axis flag.
ALL_AXES: list[RiskAxis] = [
    RiskAxis.ENGINEERING_QUALITY,
    RiskAxis.DELIVERY_SCHEDULE,
    RiskAxis.SCOPE_REQUIREMENTS,
    RiskAxis.TEAM_RESOURCING,
    RiskAxis.DEPENDENCIES_INTEGRATION,
    RiskAxis.STAKEHOLDER_BUSINESS,
    RiskAxis.BUDGET_COST,
    RiskAxis.COMPLIANCE_REGULATORY,
    RiskAxis.OTHER,
]


class ResponseStrategy(str, Enum):
    AVOID = "avoid"
    MITIGATE = "mitigate"
    TRANSFER = "transfer"
    SHARE = "share"
    ACCEPT = "accept"


class RiskStatus(str, Enum):
    OPEN = "open"
    CLOSED = "closed"
    TRIGGERED = "triggered"


class Proximity(str, Enum):
    IMMINENT = "imminent"
    NEAR_TERM = "near_term"
    MID_TERM = "mid_term"
    LONG_TERM = "long_term"


class Confidence(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ArtifactType(str, Enum):
    CHARTER = "charter"
    SCOPE_PLAN = "scope_plan"
    SCHEDULE_PLAN = "schedule_plan"
    COST_PLAN = "cost_plan"
    LESSONS_LEARNED = "lessons_learned"
    OPA = "opa"
    EEF = "eef"
