"""Chunking for the RAG ingestion layer. See docs/DESIGN.md for the
sizing rationale (400 token chunks, 60 token / 15% overlap)."""

import re

import tiktoken

from src.config import ChunkingConfig
from src.models.enums import ArtifactType
from src.rag.models import Chunk

_ENCODING = tiktoken.get_encoding(ChunkingConfig.tiktoken_encoding)

# Heuristic header patterns: markdown headers, numbered sections ("1.",
# "1.2"), or a short line ending in ":" - good enough for the PM-document
# structures this tool expects (Charter, PM Plan subsidiary docs, OPAs).
_HEADER_RE = re.compile(
    r"^(#{1,4}\s+.+|(?:\d+\.)+\d*\s+.{2,80}|[A-Z][A-Za-z0-9 /&-]{2,60}:)\s*$"
)

# Lessons Learned entries: numbered/bulleted list items, or paragraphs
# separated by blank lines.
_ENTRY_SPLIT_RE = re.compile(r"\n\s*\n|\n(?=\s*(?:\d+[.)]|[-*•])\s)")


def token_len(text: str) -> int:
    return len(_ENCODING.encode(text))


def sliding_window_chunks(text: str, chunk_size: int, overlap: int) -> list[str]:
    tokens = _ENCODING.encode(text)
    if not tokens:
        return []
    if len(tokens) <= chunk_size:
        return [text]

    chunks = []
    step = max(chunk_size - overlap, 1)
    for start in range(0, len(tokens), step):
        window = tokens[start : start + chunk_size]
        chunks.append(_ENCODING.decode(window))
        if start + chunk_size >= len(tokens):
            break
    return chunks


def _detect_sections(text: str) -> list[tuple[str | None, str]]:
    """Split text into (header, content) pairs. Falls back to a single
    (None, text) section when no headers are detected."""
    lines = text.splitlines()
    sections: list[tuple[str | None, list[str]]] = []
    current_header: str | None = None
    current_lines: list[str] = []

    for line in lines:
        if _HEADER_RE.match(line.strip()):
            if current_lines:
                sections.append((current_header, current_lines))
            current_header = line.strip()
            current_lines = []
        else:
            current_lines.append(line)
    if current_lines:
        sections.append((current_header, current_lines))

    if len(sections) <= 1 and sections and sections[0][0] is None:
        return [(None, text)]

    return [(header, "\n".join(lines).strip()) for header, lines in sections if "\n".join(lines).strip()]


def chunk_structured_document(
    text: str, artifact_type: ArtifactType, source_artifact: str
) -> list[Chunk]:
    """Section/header-aware chunking for Charter, PM Plan docs, OPA
    policies. Falls back to plain sliding-window chunking when no
    structure is detected."""
    sections = _detect_sections(text)
    chunks: list[Chunk] = []
    idx = 0
    for header, content in sections:
        if token_len(content) <= ChunkingConfig.chunk_size_tokens:
            pieces = [content]
        else:
            pieces = sliding_window_chunks(
                content, ChunkingConfig.chunk_size_tokens, ChunkingConfig.chunk_overlap_tokens
            )
        for piece in pieces:
            chunks.append(
                Chunk(
                    text=piece,
                    artifact_type=artifact_type,
                    source_artifact=source_artifact,
                    section=header,
                    chunk_index=idx,
                )
            )
            idx += 1
    return chunks


def chunk_lessons_learned(text: str, source_artifact: str) -> list[Chunk]:
    """One chunk per entry - each past lesson/risk is an atomic unit.
    An unusually long entry is sub-chunked with the same sliding window."""
    raw_entries = [e.strip() for e in _ENTRY_SPLIT_RE.split(text) if e.strip()]
    if not raw_entries:
        return []

    chunks: list[Chunk] = []
    idx = 0
    for entry in raw_entries:
        if token_len(entry) <= ChunkingConfig.chunk_size_tokens:
            pieces = [entry]
        else:
            pieces = sliding_window_chunks(
                entry, ChunkingConfig.chunk_size_tokens, ChunkingConfig.chunk_overlap_tokens
            )
        for piece in pieces:
            chunks.append(
                Chunk(
                    text=piece,
                    artifact_type=ArtifactType.LESSONS_LEARNED,
                    source_artifact=source_artifact,
                    chunk_index=idx,
                )
            )
            idx += 1
    return chunks


def chunk_artifact(text: str, artifact_type: ArtifactType, source_artifact: str) -> list[Chunk]:
    if not text or not text.strip():
        return []
    if artifact_type == ArtifactType.LESSONS_LEARNED:
        return chunk_lessons_learned(text, source_artifact)
    if artifact_type == ArtifactType.EEF and token_len(text) <= ChunkingConfig.chunk_size_tokens:
        return [Chunk(text=text.strip(), artifact_type=artifact_type, source_artifact=source_artifact)]
    return chunk_structured_document(text, artifact_type, source_artifact)
