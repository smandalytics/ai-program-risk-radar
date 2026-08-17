from datetime import datetime, timezone

from pydantic import BaseModel, Field, computed_field

from src.models.enums import Confidence, Proximity, ResponseStrategy, RiskCategory, RiskStatus


class RiskDescription(BaseModel):
    cause: str
    event: str
    effect: str

    def as_statement(self) -> str:
        return f"Because {self.cause}, {self.event} may occur, resulting in {self.effect}."


class RiskRegisterItem(BaseModel):
    id: str  # "RISK-014"
    description: RiskDescription
    category: RiskCategory
    probability_pct: float = Field(ge=0, le=100)
    impact: int = Field(ge=1, le=5)  # composite severity (cost/time/scope/quality)
    proximity: Proximity
    triggers: list[str] = Field(default_factory=list)
    owner: str = "Unassigned"
    response_strategy: ResponseStrategy
    status: RiskStatus = RiskStatus.OPEN
    ai_generated: bool = False
    grounded_in: list[str] = Field(default_factory=list)  # retrieved chunk IDs, if any
    confidence: Confidence = Confidence.LOW
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @computed_field
    @property
    def risk_score(self) -> float:
        return round((self.probability_pct / 100) * self.impact, 3)


class RiskRegisterVersion(BaseModel):
    """A frozen snapshot of the register, backing Historical overlays."""

    id: str
    label: str  # e.g. "Sprint 14 baseline"
    captured_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    items: list[RiskRegisterItem] = Field(default_factory=list)
