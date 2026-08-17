from pydantic import BaseModel, Field


class ProjectContext(BaseModel):
    """PMP-artifact-derived context, extracted (Stage 1) from uploaded program
    documents. Reviewed and editable by the user before Stage 2 generation."""

    objectives: list[str] = Field(default_factory=list)  # from Charter
    high_level_scope: str = ""
    assumptions: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    key_stakeholders: list[str] = Field(default_factory=list)
    success_criteria: list[str] = Field(default_factory=list)
    scope_baseline_summary: str | None = None  # from Scope Mgmt Plan / WBS
    schedule_baseline_summary: str | None = None  # from Schedule Mgmt Plan / roadmap
    cost_baseline_summary: str | None = None  # from Cost Mgmt Plan / budget
    historical_risks: list[str] = Field(default_factory=list)  # from Lessons Learned Register
    org_constraints: list[str] = Field(default_factory=list)  # from OPAs
    environmental_factors: list[str] = Field(default_factory=list)  # from EEFs
    source_artifacts: list[str] = Field(default_factory=list)  # which documents contributed

    @property
    def is_empty(self) -> bool:
        return not any(
            [
                self.objectives,
                self.high_level_scope,
                self.scope_baseline_summary,
                self.schedule_baseline_summary,
                self.cost_baseline_summary,
                self.historical_risks,
                self.org_constraints,
                self.environmental_factors,
            ]
        )
