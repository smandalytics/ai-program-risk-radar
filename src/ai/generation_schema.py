"""What the LLM actually returns for Stage 2 - a slimmer shape than
RiskRegisterItem (no id/risk_score/confidence, which are assigned or
derived in code after the call). See src/ai/generator.py."""

from pydantic import BaseModel, Field

from src.models.enums import Proximity, ResponseStrategy, RiskCategory


class GeneratedRiskItem(BaseModel):
    cause: str
    event: str
    effect: str
    category: RiskCategory
    probability_pct: float = Field(ge=0, le=100)
    impact: int = Field(ge=1, le=5)
    proximity: Proximity
    triggers: list[str] = Field(default_factory=list)
    owner: str
    response_strategy: ResponseStrategy
    grounded_in_chunk_ids: list[str] = Field(
        default_factory=list,
        description="IDs of the supplied document_content chunks that directly informed this risk, if any.",
    )


class GeneratedRegister(BaseModel):
    risks: list[GeneratedRiskItem]


class TargetSuggestion(BaseModel):
    category: RiskCategory
    target_score: float = Field(ge=0, le=5)
    rationale: str


class GeneratedTargetProfile(BaseModel):
    suggestions: list[TargetSuggestion]
