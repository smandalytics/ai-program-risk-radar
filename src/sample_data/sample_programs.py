"""Mock/sample data for the mock-data radar preview and the "Try a sample
program" quick-start preset. No AI calls involved in mock_risk_register();
sample_documents() feeds the real document-driven pipeline end-to-end."""

from src.models.enums import ArtifactType, Confidence, Proximity, ResponseStrategy, RiskCategory, RiskStatus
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


def sample_documents() -> dict[ArtifactType, str]:
    """Short, hand-written program documents for the "Try a sample
    program" one-click demo. Feeds the real chunking/RAG/extraction
    pipeline, not a shortcut around it."""
    return {
        ArtifactType.CHARTER: (
            "Program: Checkout Modernization\n\n"
            "Objectives: Rebuild the checkout flow ahead of a Q4 payments provider "
            "migration, improving conversion and reliability while cutting page load "
            "time in half.\n\n"
            "Scope: Redesign the checkout service, integrate the new payments "
            "provider API, and migrate existing customer payment methods.\n\n"
            "Assumptions: The current payments vendor contract remains active through "
            "the migration window. The core platform team will not undergo further "
            "reorganization during the program.\n\n"
            "Constraints: Budget capped at $850,000 for the fiscal year. Must launch "
            "before the vendor's legacy API is deprecated at the end of Q4.\n\n"
            "Key stakeholders: VP of Engineering (sponsor), Head of Payments, Director "
            "of Customer Support.\n\n"
            "Success criteria: Checkout conversion rate improves by at least 5%, "
            "checkout page load time under 1.5s, zero critical incidents in the first "
            "30 days post-launch."
        ),
        ArtifactType.SCOPE_PLAN: (
            "Scope baseline: New checkout UI, payments provider integration layer, "
            "saved-payment-method migration tooling, and updated fraud-check hooks. "
            "Out of scope: loyalty program integration, subscription billing changes."
        ),
        ArtifactType.SCHEDULE_PLAN: (
            "Schedule baseline: 12 two-week sprints. Milestone 1 (Sprint 4): payments "
            "provider sandbox integration complete. Milestone 2 (Sprint 8): UI "
            "redesign feature-complete. Milestone 3 (Sprint 11): full migration "
            "rehearsal in staging. Launch targeted for Sprint 12."
        ),
        ArtifactType.COST_PLAN: (
            "Cost baseline: $850,000 total, phased funding released per milestone. "
            "62% of budget consumed as of the most recent reporting period, tracking "
            "slightly ahead of the burn-down plan due to vendor integration overruns."
        ),
        ArtifactType.LESSONS_LEARNED: (
            "During a prior Q2 payments migration, insufficient sandbox testing led "
            "to a production outage. Root cause: the vendor's staging environment "
            "didn't mirror production rate limits.\n\n"
            "A prior program underestimated onboarding time for distributed team "
            "members, causing a 2-sprint capacity shortfall in month one.\n\n"
            "Scope creep on a prior release was traced back to an under-specified "
            "acceptance-criteria template in the backlog grooming process.\n\n"
            "A previous vendor integration shipped without a rollback plan; when an "
            "issue surfaced post-launch, the team spent 3 days building one under "
            "pressure instead of having it ready in advance."
        ),
        ArtifactType.OPA: (
            "Organizational risk policy: any risk with a computed severity above 3.5 "
            "requires a documented mitigation plan and named owner before sprint "
            "planning. Standard response-strategy guidance favors mitigate over "
            "accept for anything touching customer payment data."
        ),
        ArtifactType.EEF: (
            "The checkout service processes cardholder data and is subject to "
            "PCI-DSS compliance requirements, including an annual audit. The team is "
            "distributed across two time zones. The organization is mid-migration to "
            "a new cloud provider, which has occasionally caused unrelated "
            "infrastructure instability. Market conditions have increased pressure to "
            "ship the new checkout experience ahead of a competitor's holiday-season "
            "launch."
        ),
    }
