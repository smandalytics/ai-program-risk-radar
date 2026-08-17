import uuid

from pydantic import BaseModel, Field

from src.models.enums import ArtifactType


class Chunk(BaseModel):
    id: str = Field(default_factory=lambda: f"chunk-{uuid.uuid4().hex[:8]}")
    text: str
    artifact_type: ArtifactType
    source_artifact: str  # e.g. "Charter", "Lessons Learned Register"
    section: str | None = None  # detected header, if any
    chunk_index: int = 0  # position within its source document


class RetrievedChunk(BaseModel):
    chunk: Chunk
    score: float  # fused RRF score (or raw dense/sparse score if unfused)
