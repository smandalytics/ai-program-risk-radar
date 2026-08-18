import os


def _float_env(name: str, default: float) -> float:
    return float(os.environ.get(name, default))


def _int_env(name: str, default: int) -> int:
    return int(os.environ.get(name, default))


class LLMConfig:
    """LLM backend settings. Uses OpenRouter (OpenAI-compatible API)."""

    api_key_env: str = "OPENROUTER_API_KEY"
    base_url: str = os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    model: str = os.environ.get("OPENROUTER_MODEL", "openai/gpt-4.1-mini")
    temperature: float = _float_env("LLM_TEMPERATURE", 0.4)
    report_temperature: float = _float_env("REPORT_LLM_TEMPERATURE", 0.1)
    # Conservative default: this is a cost-conscious portfolio demo, and a
    # low/trial OpenRouter balance can't always cover 8192. 4096 leaves
    # headroom under typical low-balance ceilings while still fitting a
    # full 12-25 item risk register; raise via LLM_MAX_TOKENS once billing
    # is set up for real use.
    max_tokens: int = _int_env("LLM_MAX_TOKENS", 4096)
    max_retries: int = _int_env("LLM_MAX_RETRIES", 5)


class ChunkingConfig:
    """RAG chunking settings. See docs/DESIGN.md for the reasoning."""

    chunk_size_tokens: int = 400
    chunk_overlap_tokens: int = 60
    tiktoken_encoding: str = "cl100k_base"


class RetrievalConfig:
    top_k: int = 5
    rrf_k: int = 60  # standard Reciprocal Rank Fusion constant
