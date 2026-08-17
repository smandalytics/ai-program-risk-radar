from src.models.enums import ArtifactType
from src.rag.chunking import chunk_artifact, chunk_lessons_learned, sliding_window_chunks, token_len

LESSONS_LEARNED_SAMPLE = """\
1. During the Q2 payments migration, insufficient sandbox testing led to a
production outage. Root cause: the vendor's staging environment didn't
mirror production rate limits.

2. A prior program underestimated onboarding time for distributed team
members, causing a 2-sprint capacity shortfall in month one.

3. Scope creep on a prior release was traced back to an under-specified
acceptance criteria template in the backlog grooming process.
"""


def test_lessons_learned_splits_per_entry_not_fixed_blocks():
    chunks = chunk_lessons_learned(LESSONS_LEARNED_SAMPLE, source_artifact="Lessons Learned Register")
    assert len(chunks) == 3
    assert "payments migration" in chunks[0].text
    assert "onboarding time" in chunks[1].text
    assert "acceptance criteria" in chunks[2].text
    assert all(c.artifact_type == ArtifactType.LESSONS_LEARNED for c in chunks)


def test_long_lessons_learned_entry_is_subchunked():
    long_entry = "This is a single very long lesson entry. " * 200  # far over 400 tokens
    chunks = chunk_lessons_learned(long_entry, source_artifact="Lessons Learned Register")
    assert len(chunks) > 1
    for c in chunks:
        assert token_len(c.text) <= 400


def test_sliding_window_overlap_preserves_boundary_content():
    text = " ".join(f"word{i}" for i in range(1000))
    chunks = sliding_window_chunks(text, chunk_size=400, overlap=60)
    assert len(chunks) > 1
    # content near a chunk boundary should appear in both neighboring chunks
    assert chunks[0][-50:] in chunks[0]  # sanity: chunk is non-trivial
    overlap_words = chunks[0].split()[-10:]
    assert any(w in chunks[1] for w in overlap_words)


def test_charter_with_headers_chunks_by_section():
    charter_text = """\
Objectives:
Deliver a modernized checkout flow ahead of the Q4 payments migration.

Assumptions:
The current payments vendor contract remains in place through the program.

Constraints:
Budget is capped at $850,000 for the fiscal year.
"""
    chunks = chunk_artifact(charter_text, ArtifactType.CHARTER, source_artifact="Charter")
    sections = {c.section for c in chunks}
    assert any(s and "Objectives" in s for s in sections)
    assert any(s and "Assumptions" in s for s in sections)
    assert any(s and "Constraints" in s for s in sections)


def test_empty_text_produces_no_chunks():
    assert chunk_artifact("", ArtifactType.CHARTER, "Charter") == []
    assert chunk_artifact("   ", ArtifactType.EEF, "EEF") == []
