from pydantic import BaseModel

from src.ai.document_classifier import classify_document
from src.ingestion.file_extraction import extract_text
from src.ingestion.folder_scanner import scan_folder
from src.models.enums import ArtifactType
from src.rag.chunking import chunk_artifact
from src.rag.models import Chunk

ARTIFACT_LABELS = {
    ArtifactType.CHARTER: "Charter",
    ArtifactType.SCOPE_PLAN: "Scope Management Plan",
    ArtifactType.SCHEDULE_PLAN: "Schedule Management Plan",
    ArtifactType.COST_PLAN: "Cost Management Plan",
    ArtifactType.LESSONS_LEARNED: "Lessons Learned Register",
    ArtifactType.OPA: "Organizational Process Assets",
    ArtifactType.EEF: "Enterprise Environmental Factors",
}


class ClassifiedItem(BaseModel):
    display_name: str
    artifact_type: ArtifactType
    chunk_count: int


def process_folder_and_pasted_text(
    folder_path: str,
    pasted_text: str,
) -> tuple[list[Chunk], list[ClassifiedItem]]:
    """Scans folder_path (if non-blank) for PDF/DOCX/TXT files, classifies
    each one (and the optional pasted_text) into a PMP artifact type via
    AI, chunks it, and returns the combined chunks plus a summary of what
    was classified as what.

    A classify_document RuntimeError (e.g. missing API key) is allowed to
    propagate immediately rather than being caught per-file - every
    subsequent call would fail identically, and unlike plain indexing,
    there's no way to chunk a file without knowing its artifact type."""
    all_chunks: list[Chunk] = []
    summary: list[ClassifiedItem] = []

    if folder_path and folder_path.strip():
        scan_result = scan_folder(folder_path.strip())  # FolderScanError propagates to the caller
        for scanned_file in scan_result.files:
            text = extract_text(scanned_file.content, scanned_file.filename)
            if not text or not text.strip():
                continue
            classification = classify_document(text, filename=scanned_file.relative_path)
            label = ARTIFACT_LABELS[classification.artifact_type]
            chunks = chunk_artifact(
                text, classification.artifact_type,
                source_artifact=f"{label} ({scanned_file.filename})",
            )
            all_chunks.extend(chunks)
            summary.append(ClassifiedItem(
                display_name=scanned_file.relative_path,
                artifact_type=classification.artifact_type,
                chunk_count=len(chunks),
            ))

    if pasted_text and pasted_text.strip():
        classification = classify_document(pasted_text, filename=None)
        label = ARTIFACT_LABELS[classification.artifact_type]
        chunks = chunk_artifact(pasted_text, classification.artifact_type, source_artifact=label)
        all_chunks.extend(chunks)
        summary.append(ClassifiedItem(
            display_name="(pasted text)",
            artifact_type=classification.artifact_type,
            chunk_count=len(chunks),
        ))

    return all_chunks, summary


def input_richness(chunk_count: int) -> str:
    if chunk_count == 0:
        return "No documents supplied — generation will rely on whatever else the register alone provides."
    if chunk_count < 5:
        return "Thin — a few document chunks available to ground generation."
    if chunk_count < 20:
        return "Moderate — a reasonable evidence base for grounded generation."
    return "Rich — substantial document evidence available to ground generation."
