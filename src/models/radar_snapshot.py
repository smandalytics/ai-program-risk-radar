from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

from src.models.enums import RiskAxis


class AxisScore(BaseModel):
    aggregate_score: float | None = None  # sum of item scores (each in [0,5]); unbounded; None = "no data"
    hottest_risk_id: str | None = None
    hottest_risk_score: float | None = None
    item_count: int = 0


class RadarSnapshot(BaseModel):
    id: str
    label: Literal["current", "target", "historical"]
    snapshot_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    historical_label: str | None = None  # e.g. "Sprint 14 baseline"
    axis_scores: dict[RiskAxis, AxisScore] = Field(default_factory=dict)
    source_register_version_id: str | None = None
