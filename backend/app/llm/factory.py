"""LLM provider factory – uses LangChain chat models under the hood.

Adding a new provider is a one-liner: install its langchain package and
add a case below (e.g. ``pip install langchain-google-genai``).
"""

from __future__ import annotations

from app.config import settings
from app.llm.base import LLMProvider


_instance: LLMProvider | None = None


def _build_chat_model():
    """Instantiate the appropriate LangChain chat model from settings."""
    provider = settings.LLM_PROVIDER

    common = {
        "model": settings.LLM_MODEL,
        "temperature": settings.LLM_TEMPERATURE,
        "max_tokens": settings.LLM_MAX_TOKENS,
    }

    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_BASE_URL,
            **common,
        )

    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            api_key=settings.LLM_API_KEY,
            **common,
        )

    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            google_api_key=settings.LLM_API_KEY,
            **common,
        )

    if provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(**common)

    raise ValueError(f"Unknown LLM provider: {provider}")


def get_llm_provider() -> LLMProvider:
    """Return the configured LLM provider (singleton)."""
    global _instance
    if _instance is not None:
        return _instance

    from app.llm.langchain_provider import LangChainProvider
    _instance = LangChainProvider(_build_chat_model())
    return _instance


async def close_llm_provider() -> None:
    global _instance
    if _instance is not None:
        await _instance.close()
        _instance = None
