from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

from src.models.enums import RiskCategory


class AxisScore(BaseModel):
    aggregate_score: float | None = None  # 0-5; None = "no data", 0 = "no risk"
    hottest_risk_id: str | None = None
    hottest_risk_score: float | None = None
    item_count: int = 0


class RadarSnapshot(BaseModel):
    id: str
    label: Literal["current", "target", "historical"]
    snapshot_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    historical_label: str | None = None  # e.g. "Sprint 14 baseline"
    category_scores: dict[RiskCategory, AxisScore] = Field(default_factory=dict)
    source_register_version_id: str | None = None


class TargetProfile(BaseModel):
    id: str
    set_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    method: Literal["user_set", "ai_suggested"]
    category_targets: dict[RiskCategory, float] = Field(default_factory=dict)  # 0-5
    rationale: dict[RiskCategory, str] = Field(default_factory=dict)  # populated if ai_suggested
