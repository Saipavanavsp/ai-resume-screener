"""LLM provider factory.

Returns a LangChain chat model for the configured provider, or ``None`` in demo
mode. Agents check for ``None`` and use their documented heuristic path instead
of silently swallowing errors.
"""
from __future__ import annotations

import logging
from typing import TypeVar

from pydantic import BaseModel

from app.config import get_settings

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class LLMError(RuntimeError):
    """Raised when a configured LLM call fails (network, quota, bad output)."""


def get_chat_model():
    s = get_settings()
    provider = s.effective_provider
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=s.gemini_model, google_api_key=s.google_api_key, temperature=0,
            timeout=s.llm_timeout_seconds, max_retries=2,
        )
    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=s.anthropic_model, api_key=s.anthropic_api_key, temperature=0,
            timeout=s.llm_timeout_seconds, max_retries=2,
        )
    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=s.openai_model, api_key=s.openai_api_key, temperature=0,
            timeout=s.llm_timeout_seconds, max_retries=2,
        )
    return None


def structured_call(schema: type[T], system: str, user: str) -> T | None:
    """Invoke the LLM with structured output. Returns None in demo mode.

    Raises LLMError on failure so the pipeline can record the error on the
    candidate instead of pretending a heuristic result came from the model.
    """
    model = get_chat_model()
    if model is None:
        return None
    try:
        result = model.with_structured_output(schema).invoke(
            [("system", system), ("human", user)]
        )
    except Exception as exc:  # provider SDKs raise many exception types
        logger.exception("LLM call failed")
        raise LLMError(f"{type(exc).__name__}: {exc}") from exc
    if result is None:
        raise LLMError("LLM returned no parseable structured output")
    return result
