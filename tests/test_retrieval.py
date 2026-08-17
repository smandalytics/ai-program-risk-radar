import pytest

from src.models.enums import ArtifactType
from src.rag.models import Chunk
from src.rag.retriever import HybridRetriever


@pytest.fixture(scope="module")
def retriever() -> HybridRetriever:
    chunks = [
        Chunk(
            id="charter-1",
            text="The program objective is to modernize the checkout experience.",
            artifact_type=ArtifactType.CHARTER,
            source_artifact="Charter",
        ),
        Chunk(
            id="cost-1",
            text="The total approved budget for this fiscal year is $850,000, tracked under OPA-4 policy.",
            artifact_type=ArtifactType.COST_PLAN,
            source_artifact="Cost Management Plan",
        ),
        Chunk(
            id="cost-2",
            text="Budget consumption is reviewed monthly against the phased funding model baseline.",
            artifact_type=ArtifactType.COST_PLAN,
            source_artifact="Cost Management Plan",
        ),
        Chunk(
            id="lessons-1",
            text="A prior payments migration caused a production outage due to insufficient sandbox testing.",
            artifact_type=ArtifactType.LESSONS_LEARNED,
            source_artifact="Lessons Learned Register",
        ),
        Chunk(
            id="lessons-2",
            text="Distributed team onboarding took longer than planned, causing a capacity shortfall.",
            artifact_type=ArtifactType.LESSONS_LEARNED,
            source_artifact="Lessons Learned Register",
        ),
    ]
    r = HybridRetriever()
    r.build(chunks)
    return r


def test_artifact_type_filter_excludes_other_types(retriever: HybridRetriever):
    results = retriever.retrieve("budget and funding", artifact_type=ArtifactType.COST_PLAN, top_k=5)
    assert results
    assert all(rc.chunk.artifact_type == ArtifactType.COST_PLAN for rc in results)
    returned_ids = {rc.chunk.id for rc in results}
    assert "charter-1" not in returned_ids
    assert "lessons-1" not in returned_ids
    assert "lessons-2" not in returned_ids


def test_no_filter_can_return_any_type(retriever: HybridRetriever):
    results = retriever.retrieve("program and budget and lessons", top_k=5)
    returned_types = {rc.chunk.artifact_type for rc in results}
    assert len(returned_types) > 1  # not artificially narrowed


def test_empty_index_returns_nothing():
    empty_retriever = HybridRetriever()
    empty_retriever.build([])
    assert empty_retriever.is_empty
    assert empty_retriever.retrieve("anything", top_k=5) == []


def test_sparse_side_surfaces_exact_acronym_match(retriever: HybridRetriever):
    # "OPA-4" is a specific policy code that only appears verbatim in
    # cost-1. A pure-dense search on this odd token could easily miss it -
    # BM25's exact term match should surface it reliably.
    results = retriever.retrieve("OPA-4", top_k=3)
    returned_ids = [rc.chunk.id for rc in results]
    assert "cost-1" in returned_ids


def test_dense_side_surfaces_conceptual_match_with_no_shared_keywords(retriever: HybridRetriever):
    # No literal keyword overlap with lessons-1's wording ("payments
    # migration", "production outage", "sandbox testing"), but it's the
    # same concept - only the dense/semantic side can find this.
    results = retriever.retrieve("what went wrong during a vendor system rollout in the past", top_k=3)
    returned_ids = [rc.chunk.id for rc in results]
    assert "lessons-1" in returned_ids
