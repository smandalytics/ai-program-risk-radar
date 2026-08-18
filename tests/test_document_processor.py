from unittest.mock import MagicMock, patch

import pytest

from src.ai.document_classifier import DocumentClassification
from src.ingestion.document_processor import process_folder_and_pasted_text
from src.ingestion.folder_scanner import FolderScanResult, ScannedFile
from src.models.enums import ArtifactType


def _scanned_file(name: str, text: str) -> ScannedFile:
    return ScannedFile(filename=name, relative_path=name, content=text.encode())


def test_folder_files_are_scanned_extracted_classified_and_chunked():
    scan_result = FolderScanResult(
        files=[_scanned_file("charter.txt", "Program charter content about objectives.")],
        skipped=[],
    )
    classification = DocumentClassification(artifact_type=ArtifactType.CHARTER, rationale="looks like a charter")

    with patch("src.ingestion.document_processor.scan_folder", return_value=scan_result), \
         patch("src.ingestion.document_processor.classify_document", return_value=classification):
        chunks, summary = process_folder_and_pasted_text("/fake/folder", "")

    assert len(chunks) >= 1
    assert all(c.artifact_type == ArtifactType.CHARTER for c in chunks)
    assert len(summary) == 1
    assert summary[0].display_name == "charter.txt"
    assert summary[0].artifact_type == ArtifactType.CHARTER


def test_pasted_text_is_classified_and_chunked():
    classification = DocumentClassification(artifact_type=ArtifactType.EEF, rationale="market conditions")

    with patch("src.ingestion.document_processor.classify_document", return_value=classification):
        chunks, summary = process_folder_and_pasted_text("", "Some environmental factors text.")

    assert len(chunks) >= 1
    assert chunks[0].artifact_type == ArtifactType.EEF
    assert summary[0].display_name == "(pasted text)"


def test_empty_folder_path_and_empty_paste_returns_nothing():
    chunks, summary = process_folder_and_pasted_text("", "")

    assert chunks == []
    assert summary == []


def test_classification_runtime_error_propagates_not_swallowed():
    scan_result = FolderScanResult(
        files=[_scanned_file("charter.txt", "content"), _scanned_file("scope.txt", "content")],
        skipped=[],
    )

    with patch("src.ingestion.document_processor.scan_folder", return_value=scan_result), \
         patch("src.ingestion.document_processor.classify_document", side_effect=RuntimeError("no API key")):
        with pytest.raises(RuntimeError, match="no API key"):
            process_folder_and_pasted_text("/fake/folder", "")


def test_blank_extracted_text_is_skipped_without_classifying():
    scan_result = FolderScanResult(
        files=[_scanned_file("empty.txt", "   ")],
        skipped=[],
    )

    with patch("src.ingestion.document_processor.scan_folder", return_value=scan_result), \
         patch("src.ingestion.document_processor.classify_document") as mock_classify:
        chunks, summary = process_folder_and_pasted_text("/fake/folder", "")

    assert chunks == []
    assert summary == []
    mock_classify.assert_not_called()


def test_folder_scan_error_propagates():
    from src.ingestion.folder_scanner import FolderScanError

    with patch("src.ingestion.document_processor.scan_folder", side_effect=FolderScanError("not found")):
        with pytest.raises(FolderScanError, match="not found"):
            process_folder_and_pasted_text("/nonexistent", "")
