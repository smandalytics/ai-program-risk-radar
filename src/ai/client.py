"""Thin OpenRouter client wrapper (OpenAI-compatible API)."""

import json
from typing import TypeVar

from openai import OpenAI
from pydantic import BaseModel

from src.config import LLMConfig

T = TypeVar("T", bound=BaseModel)


def get_client() -> OpenAI:
    import os

    api_key = os.environ.get(LLMConfig.api_key_env) or _from_streamlit_secrets()
    if not api_key:
        raise RuntimeError(
            f"{LLMConfig.api_key_env} not set. Copy .streamlit/secrets.toml.example "
            "to .streamlit/secrets.toml and fill in your OpenRouter API key."
        )
    return OpenAI(api_key=api_key, base_url=LLMConfig.base_url)


def _from_streamlit_secrets() -> str | None:
    try:
        import streamlit as st

        return st.secrets.get(LLMConfig.api_key_env)
    except Exception:
        return None


def call_structured(
    system_prompt: str,
    user_prompt: str,
    response_model: type[T],
    temperature: float,
    max_tokens: int | None = None,
) -> T:
    """Calls the LLM asking for JSON matching response_model's schema.

    Tries OpenAI-compatible structured-output (response_format json_schema)
    first; on failure (provider/model doesn't support it - support varies
    across OpenRouter's routed backends) falls back to a strict prompt-
    enforced JSON instruction + Pydantic validation. Either path retries
    up to LLMConfig.max_retries on schema-validation failure.

    max_tokens defaults to LLMConfig.max_tokens when omitted - pass a
    smaller value for calls with an inherently small response shape (e.g.
    a single-enum classification) to bound worst-case cost/latency on the
    prompt-enforced-JSON fallback path, which has no schema-based stop.
    """
    client = get_client()
    schema = response_model.model_json_schema()
    effective_max_tokens = max_tokens if max_tokens is not None else LLMConfig.max_tokens
    last_error: Exception | None = None

    for attempt in range(LLMConfig.max_retries):
        try:
            content = _call_with_schema(
                client, system_prompt, user_prompt, response_model, schema, temperature, effective_max_tokens
            )
        except Exception:
            try:
                content = _call_with_prompt_enforced_json(
                    client, system_prompt, user_prompt, schema, temperature, effective_max_tokens
                )
            except Exception as api_error:
                # A real API-level failure (auth, payment/credits, rate limit,
                # network) on the fallback path too - not a schema/validation
                # issue retrying would fix, so fail fast with a clear message
                # instead of burning through max_retries or letting a raw
                # traceback surface in the UI.
                raise RuntimeError(f"OpenRouter request failed: {api_error}") from api_error

        try:
            return response_model.model_validate_json(content)
        except Exception as e:  # noqa: BLE001 - retry on any validation failure
            last_error = e
            continue

    raise RuntimeError(f"LLM response failed schema validation after {LLMConfig.max_retries} attempts: {last_error}")


def _call_with_schema(client, system_prompt, user_prompt, response_model, schema, temperature, max_tokens) -> str:
    response = client.chat.completions.create(
        model=LLMConfig.model,
        temperature=temperature,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {"name": response_model.__name__, "schema": schema, "strict": True},
        },
    )
    return response.choices[0].message.content


def _call_with_prompt_enforced_json(client, system_prompt, user_prompt, schema, temperature, max_tokens) -> str:
    strict_system = (
        f"{system_prompt}\n\nRespond with ONLY valid JSON matching this schema, "
        f"no prose, no markdown fences:\n{json.dumps(schema)}"
    )
    response = client.chat.completions.create(
        model=LLMConfig.model,
        temperature=temperature,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": strict_system},
            {"role": "user", "content": user_prompt},
        ],
    )
    content = response.choices[0].message.content.strip()
    if content.startswith("```"):
        content = content.strip("`")
        if content.startswith("json"):
            content = content[4:]
    return content.strip()
