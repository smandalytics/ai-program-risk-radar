"""Mock/sample data for the Phase 0 static radar and the "Try a sample
program" quick-start preset. No AI calls involved here."""

from src.models.enums import Confidence, Proximity, ResponseStrategy, RiskCategory, RiskStatus
from src.models.program_inputs import (
    AgileInputs,
    BudgetInputs,
    ComplianceInputs,
    DependencyInputs,
    ProgramInputs,
    ScopeInputs,
    StakeholderInputs,
    TeamInputs,
)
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


def sample_program_inputs() -> ProgramInputs:
    return ProgramInputs(
        program_name="Checkout Modernization",
        team=TeamInputs(size=9, seniority_mix="4 senior / 3 mid / 2 junior", new_team_members=2, distributed_team=True),
        agile=AgileInputs(sprint_length_weeks=2, velocity_trend="volatile", sprints_completed=11),
        scope=ScopeInputs(requirements_stability="evolving", backlog_maturity="partially_groomed"),
        dependencies=DependencyInputs(external_teams=2, third_party_integrations=1,
                                       critical_path_dependencies=["Payments API v3 migration"]),
        budget=BudgetInputs(total_budget_usd=850_000, budget_consumed_pct=62, funding_model="phased"),
        compliance=ComplianceInputs(regulatory_context=["PCI-DSS"]),
        stakeholders=StakeholderInputs(executive_sponsor_engagement="low", stakeholder_alignment="mixed"),
        narrative_context=(
            "Rebuilding the checkout flow ahead of a Q4 payments provider migration. "
            "Team recently absorbed two new hires and has had inconsistent sprint velocity."
        ),
    )
