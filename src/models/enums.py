from enum import Enum


class RiskCategory(str, Enum):
    ENGINEERING_QUALITY = "engineering_quality"
    DELIVERY_SCHEDULE = "delivery_schedule"
    SCOPE_REQUIREMENTS = "scope_requirements"
    TEAM_RESOURCING = "team_resourcing"
    DEPENDENCIES_INTEGRATION = "dependencies_integration"
    STAKEHOLDER_BUSINESS = "stakeholder_business"
    BUDGET_COST = "budget_cost"
    COMPLIANCE_REGULATORY = "compliance_regulatory"
    OTHER = "other"  # genuine overflow bucket - not a forced quota, see generator.py


RADAR_AXIS_LABELS: dict[RiskCategory, str] = {
    RiskCategory.ENGINEERING_QUALITY: "Engineering & Technical Quality",
    RiskCategory.DELIVERY_SCHEDULE: "Delivery & Schedule Predictability",
    RiskCategory.SCOPE_REQUIREMENTS: "Scope & Requirements Volatility",
    RiskCategory.TEAM_RESOURCING: "Team & Resourcing",
    RiskCategory.DEPENDENCIES_INTEGRATION: "Dependencies & Integration",
    RiskCategory.STAKEHOLDER_BUSINESS: "Stakeholder & Business Alignment",
    RiskCategory.BUDGET_COST: "Budget & Cost",
    RiskCategory.COMPLIANCE_REGULATORY: "Compliance & Regulatory",
    RiskCategory.OTHER: "Other",
}

# All 9 axes are always selectable; which ones actually render is governed
# by the user's axis selection + context-sufficiency gate in app.py, not by
# a hidden per-category flag.
ALL_AXES: list[RiskCategory] = [
    RiskCategory.ENGINEERING_QUALITY,
    RiskCategory.DELIVERY_SCHEDULE,
    RiskCategory.SCOPE_REQUIREMENTS,
    RiskCategory.TEAM_RESOURCING,
    RiskCategory.DEPENDENCIES_INTEGRATION,
    RiskCategory.STAKEHOLDER_BUSINESS,
    RiskCategory.BUDGET_COST,
    RiskCategory.COMPLIANCE_REGULATORY,
    RiskCategory.OTHER,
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
