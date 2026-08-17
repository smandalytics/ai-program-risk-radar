from src.ingestion.file_extraction import extract_text
from src.models.enums import ArtifactType
from src.rag.chunking import chunk_artifact
from src.rag.models import Chunk

_ARTIFACT_LABELS = {
    ArtifactType.CHARTER: "Charter",
    ArtifactType.SCOPE_PLAN: "Scope Management Plan",
    ArtifactType.SCHEDULE_PLAN: "Schedule Management Plan",
    ArtifactType.COST_PLAN: "Cost Management Plan",
    ArtifactType.LESSONS_LEARNED: "Lessons Learned Register",
    ArtifactType.OPA: "Organizational Process Assets",
    ArtifactType.EEF: "Enterprise Environmental Factors",
}


def process_artifact_inputs(
    uploaded_files: dict[ArtifactType, list],  # artifact_type -> list of Streamlit UploadedFile
    pasted_text: dict[ArtifactType, str],  # artifact_type -> raw pasted text
) -> list[Chunk]:
    """Extract text from every supplied source, chunk it per artifact
    type, and return the combined chunk list ready for indexing."""
    all_chunks: list[Chunk] = []

    for artifact_type, files in uploaded_files.items():
        label = _ARTIFACT_LABELS[artifact_type]
        for f in files or []:
            text = extract_text(f.getvalue(), f.name)
            all_chunks.extend(chunk_artifact(text, artifact_type, source_artifact=f"{label} ({f.name})"))

    for artifact_type, text in pasted_text.items():
        if text and text.strip():
            label = _ARTIFACT_LABELS[artifact_type]
            all_chunks.extend(chunk_artifact(text, artifact_type, source_artifact=label))

    return all_chunks


def input_richness(chunk_count: int) -> str:
    if chunk_count == 0:
        return "No documents supplied — generation will rely on Quick Parameters only."
    if chunk_count < 5:
        return "Thin — a few document chunks available to ground generation."
    if chunk_count < 20:
        return "Moderate — a reasonable evidence base for grounded generation."
    return "Rich — substantial document evidence available to ground generation."
