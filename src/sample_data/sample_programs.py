"""Mock risk register for the "Load example register" option (see
src/sample_data/sample_documents/ for hand-written sample program
documents - upload/paste those to exercise the real pipeline)."""

from src.models.enums import Confidence, Proximity, ResponseStrategy, RiskCategory, RiskStatus
from src.models.risk_register import RiskDescription, RiskRegisterItem


def mock_risk_register() -> list[RiskRegisterItem]:
    raw = [
        ("RISK-001", RiskCategory.ENGINEERING_QUALITY, "years of accumulated tech debt in the checkout service",
         "a routine change introduces a regression", "a production incident during peak traffic",
         65, 4, Proximity.NEAR_TERM, ResponseStrategy.MITIGATE),
        ("RISK-002", RiskCategory.DELIVERY_SCHEDULE, "the team's velocity has been volatile for 3 sprints",
         "the next release commitment is missed", "the launch date slips by 2+ weeks",
         55, 3, Proximity.IMMINENT, ResponseStrategy.MITIGATE),
        ("RISK-003", RiskCategory.SCOPE_REQUIREMENTS, "the backlog is only partially groomed",
         "requirements shift mid-sprint", "rework and scope creep across the quarter",
         70, 3, Proximity.NEAR_TERM, ResponseStrategy.MITIGATE),
        ("RISK-004", RiskCategory.TEAM_RESOURCING, "two senior engineers are new to the team",
         "critical-path work stalls waiting on ramp-up", "a 1-2 sprint capacity shortfall",
         40, 3, Proximity.MID_TERM, ResponseStrategy.ACCEPT),
        ("RISK-005", RiskCategory.DEPENDENCIES_INTEGRATION, "a third-party payments API is in active migration",
         "the vendor's breaking change lands before our integration is updated", "checkout downtime",
         35, 5, Proximity.MID_TERM, ResponseStrategy.TRANSFER),
        ("RISK-006", RiskCategory.STAKEHOLDER_BUSINESS, "the exec sponsor has been disengaged this quarter",
         "priorities get reshuffled without warning", "the team re-plans mid-sprint, losing momentum",
         30, 3, Proximity.LONG_TERM, ResponseStrategy.ACCEPT),
        ("RISK-007", RiskCategory.BUDGET_COST, "cloud spend has grown faster than the budget plan assumed",
         "the program exceeds its quarterly budget", "a funding review freezes discretionary work",
         45, 3, Proximity.MID_TERM, ResponseStrategy.MITIGATE),
        ("RISK-008", RiskCategory.ENGINEERING_QUALITY, "test coverage on the new module is below the team norm",
         "an untested edge case ships", "a customer-facing defect requiring a hotfix",
         50, 2, Proximity.NEAR_TERM, ResponseStrategy.MITIGATE),
    ]
    return [
        RiskRegisterItem(
            id=id_,
            description=RiskDescription(cause=cause, event=event, effect=effect),
            category=category,
            probability_pct=prob,
            impact=impact,
            proximity=prox,
            triggers=[],
            response_strategy=strategy,
            status=RiskStatus.OPEN,
            ai_generated=False,
            confidence=Confidence.MEDIUM,
        )
        for id_, category, cause, event, effect, prob, impact, prox, strategy in raw
    ]
