from typing import Literal

from pydantic import BaseModel, Field


class TeamInputs(BaseModel):
    size: int = Field(ge=1, default=8)
    seniority_mix: str | None = None  # e.g. "3 senior / 3 mid / 2 junior"
    new_team_members: int = 0
    distributed_team: bool = False


class AgileInputs(BaseModel):
    sprint_length_weeks: int = Field(ge=1, default=2)
    velocity_trend: Literal["stable", "improving", "declining", "volatile"] = "stable"
    average_velocity: float | None = None
    sprints_completed: int | None = None


class ScopeInputs(BaseModel):
    requirements_stability: Literal["stable", "evolving", "highly_volatile"] = "evolving"
    backlog_maturity: Literal["well_groomed", "partially_groomed", "immature"] = "partially_groomed"


class DependencyInputs(BaseModel):
    external_teams: int = 0
    third_party_integrations: int = 0
    critical_path_dependencies: list[str] = Field(default_factory=list)


class BudgetInputs(BaseModel):
    total_budget_usd: float | None = None
    budget_consumed_pct: float | None = Field(default=None, ge=0, le=100)
    funding_model: Literal["fixed", "time_and_materials", "phased"] | None = None


class ComplianceInputs(BaseModel):
    regulatory_context: list[str] = Field(default_factory=list)
    compliance_deadlines: list[str] = Field(default_factory=list)

    @property
    def is_regulated(self) -> bool:
        return bool(self.regulatory_context)


class StakeholderInputs(BaseModel):
    executive_sponsor_engagement: Literal["high", "medium", "low"] | None = None
    stakeholder_alignment: Literal["aligned", "mixed", "conflicted"] | None = None


class ProgramInputs(BaseModel):
    program_name: str = "Untitled Program"
    team: TeamInputs = Field(default_factory=TeamInputs)
    agile: AgileInputs = Field(default_factory=AgileInputs)
    scope: ScopeInputs = Field(default_factory=ScopeInputs)
    dependencies: DependencyInputs = Field(default_factory=DependencyInputs)
    budget: BudgetInputs = Field(default_factory=BudgetInputs)
    compliance: ComplianceInputs = Field(default_factory=ComplianceInputs)
    stakeholders: StakeholderInputs = Field(default_factory=StakeholderInputs)
    narrative_context: str = ""
