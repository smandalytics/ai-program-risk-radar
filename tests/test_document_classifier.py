from unittest.mock import patch

from src.ai.document_classifier import _SNIPPET_MAX_TOKENS, classify_document, _ENCODING
from src.config import LLMConfig
from src.models.enums import ArtifactType


def _mock_classification(artifact_type=ArtifactType.CHARTER):
    from src.ai.document_classifier import DocumentClassification

    return DocumentClassification(artifact_type=artifact_type, rationale="mock rationale")


def test_returns_mocked_classification():
    mock_result = _mock_classification(ArtifactType.LESSONS_LEARNED)
    with patch("src.ai.document_classifier.call_structured", return_value=mock_result) as mocked:
        result = classify_document("some lessons learned text", filename="lessons.txt")

    assert result.artifact_type == ArtifactType.LESSONS_LEARNED
    assert mocked.called


def test_uses_report_temperature_and_small_max_tokens():
    with patch("src.ai.document_classifier.call_structured", return_value=_mock_classification()) as mocked:
        classify_document("some text", filename="charter.pdf")

    _, kwargs = mocked.call_args
    assert kwargs["temperature"] == LLMConfig.report_temperature
    assert kwargs["max_tokens"] == 300
    assert kwargs["max_tokens"] < LLMConfig.max_tokens


def test_snippet_is_truncated_for_long_input():
    from src.ai.document_classifier import _snippet

    long_text = "word " * 5000  # far more than _SNIPPET_MAX_TOKENS
    truncated = _snippet(long_text)

    assert len(_ENCODING.encode(truncated)) <= _SNIPPET_MAX_TOKENS
    assert len(_ENCODING.encode(long_text)) > _SNIPPET_MAX_TOKENS  # sanity: input really was longer

    with patch("src.ai.document_classifier.call_structured", return_value=_mock_classification()) as mocked:
        classify_document(long_text, filename="charter.pdf")

    _, kwargs = mocked.call_args
    # The full (untruncated) long_text must not appear verbatim in the prompt.
    assert long_text not in kwargs["user_prompt"]


def test_short_input_is_not_truncated():
    short_text = "This is a short charter document."
    with patch("src.ai.document_classifier.call_structured", return_value=_mock_classification()) as mocked:
        classify_document(short_text, filename="charter.pdf")

    _, kwargs = mocked.call_args
    assert short_text in kwargs["user_prompt"]


def test_filename_none_uses_placeholder():
    with patch("src.ai.document_classifier.call_structured", return_value=_mock_classification()) as mocked:
        classify_document("some pasted text", filename=None)

    _, kwargs = mocked.call_args
    assert "pasted text, no filename" in kwargs["user_prompt"]
