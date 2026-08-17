from unittest.mock import patch

from src.ai.generation_schema import GeneratedRegister, GeneratedRiskItem
from src.ai.generator import generate_register
from src.models.enums import ArtifactType, Confidence, Proximity, ResponseStrategy, RiskCategory
from src.models.program_inputs import ProgramInputs
from src.models.project_context import ProjectContext
from src.rag.models import Chunk
from src.rag.retriever import HybridRetriever


def _mock_risk(category: RiskCategory, grounded_in_chunk_ids: list[str] | None = None) -> GeneratedRiskItem:
    return GeneratedRiskItem(
        cause="c", event="e", effect="f",
        category=category,
        probability_pct=50, impact=3,
        proximity=Proximity.NEAR_TERM,
        triggers=[],
        owner="Eng Lead",
        response_strategy=ResponseStrategy.MITIGATE,
        grounded_in_chunk_ids=grounded_in_chunk_ids or [],
    )


def test_grounded_risk_gets_high_confidence():
    chunk = Chunk(
        id="chunk-abc123", text="historical outage",
        artifact_type=ArtifactType.LESSONS_LEARNED, source_artifact="Lessons Learned",
    )
    retriever = HybridRetriever()
    retriever.build([chunk])

    mock_register = GeneratedRegister(risks=[_mock_risk(RiskCategory.ENGINEERING_QUALITY, ["chunk-abc123"])])

    with patch("src.ai.generator.call_structured", return_value=mock_register):
        items = generate_register(ProgramInputs(), ProjectContext(), retriever)

    assert len(items) == 1
    assert items[0].confidence == Confidence.HIGH
    assert items[0].grounded_in == ["chunk-abc123"]


def test_hallucinated_chunk_id_is_filtered_out_and_does_not_grant_high_confidence():
    mock_register = GeneratedRegister(
        risks=[_mock_risk(RiskCategory.BUDGET_COST, ["chunk-does-not-exist"])]
    )

    with patch("src.ai.generator.call_structured", return_value=mock_register):
        items = generate_register(ProgramInputs(), ProjectContext(), None)

    assert items[0].grounded_in == []
    assert items[0].confidence == Confidence.LOW


def test_ungrounded_risk_with_context_gets_medium_confidence():
    context = ProjectContext(objectives=["Modernize checkout"])
    mock_register = GeneratedRegister(risks=[_mock_risk(RiskCategory.TEAM_RESOURCING)])

    with patch("src.ai.generator.call_structured", return_value=mock_register):
        items = generate_register(ProgramInputs(), context, None)

    assert items[0].confidence == Confidence.MEDIUM


def test_ungrounded_risk_with_no_context_gets_low_confidence():
    mock_register = GeneratedRegister(risks=[_mock_risk(RiskCategory.STAKEHOLDER_BUSINESS)])

    with patch("src.ai.generator.call_structured", return_value=mock_register):
        items = generate_register(ProgramInputs(), ProjectContext(), None)

    assert items[0].confidence == Confidence.LOW


def test_ids_assigned_sequentially():
    mock_register = GeneratedRegister(
        risks=[_mock_risk(RiskCategory.BUDGET_COST), _mock_risk(RiskCategory.TEAM_RESOURCING)]
    )
    with patch("src.ai.generator.call_structured", return_value=mock_register):
        items = generate_register(ProgramInputs(), ProjectContext(), None)

    assert [item.id for item in items] == ["RISK-001", "RISK-002"]
