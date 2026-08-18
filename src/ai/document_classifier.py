"""Classifies a scanned document's text into one of the 7 PMP artifact
types, for the folder-based ingestion path (see docs/DESIGN.md and
src/ingestion/folder_scanner.py). Every document is forced into one of
the 7 - there's deliberately no "unrecognized" escape hatch here; file-
count/extension caps in folder_scanner.py and the visible classification
summary in app.py are the mitigation instead.
"""

import tiktoken
from pydantic import BaseModel

from src.ai.client import call_structured
from src.ai.prompt_builder import INJECTION_GUARDRAIL
from src.config import ChunkingConfig, LLMConfig
from src.models.enums import ArtifactType

_ENCODING = tiktoken.get_encoding(ChunkingConfig.tiktoken_encoding)
_SNIPPET_MAX_TOKENS = 1500
_MAX_TOKENS_RESPONSE = 300

_ARTIFACT_TYPE_DESCRIPTIONS = {
    ArtifactType.CHARTER: "Objectives, high-level scope, assumptions, constraints, key stakeholders, success criteria.",
    ArtifactType.SCOPE_PLAN: "WBS, requirements document.",
    ArtifactType.SCHEDULE_PLAN: "Roadmap, milestones, sprint cadence.",
    ArtifactType.COST_PLAN: "Budget.",
    ArtifactType.LESSONS_LEARNED: "Past risks/issues from prior similar programs — mined for recurring patterns.",
    ArtifactType.OPA: "Risk categories/templates, thresholds, response policies.",
    ArtifactType.EEF: "Market conditions, regulatory climate, org culture, tooling.",
}

_CATEGORY_LIST = "\n".join(f"- {t.value}: {desc}" for t, desc in _ARTIFACT_TYPE_DESCRIPTIONS.items())

SYSTEM_PROMPT = f"""You are classifying a program document into exactly \
one of these 7 PMP artifact types:

{_CATEGORY_LIST}

The filename is a useful hint (a file literally named "charter.pdf" is \
probably a Charter) but is not decisive on its own - weigh it alongside \
the actual content. You MUST pick exactly one of the 7 types listed \
above, even if the fit is imperfect - pick whichever is the closest \
match.

{INJECTION_GUARDRAIL}"""


class DocumentClassification(BaseModel):
    artifact_type: ArtifactType
    rationale: str


def _snippet(text: str) -> str:
    tokens = _ENCODING.encode(text)
    if len(tokens) <= _SNIPPET_MAX_TOKENS:
        return text
    return _ENCODING.decode(tokens[:_SNIPPET_MAX_TOKENS])


def classify_document(text: str, filename: str | None = None) -> DocumentClassification:
    filename_label = filename or "(pasted text, no filename)"
    user_prompt = (
        f'Filename: "{filename_label}"\n\n'
        f"<document_content>\n{_snippet(text)}\n</document_content>"
    )
    return call_structured(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_model=DocumentClassification,
        temperature=LLMConfig.report_temperature,
        max_tokens=_MAX_TOKENS_RESPONSE,
    )
