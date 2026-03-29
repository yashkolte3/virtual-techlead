"""LLM provider backed by LangChain chat models.

A single implementation that works with any LangChain-compatible model:
ChatOpenAI, ChatAnthropic, ChatGoogleGenerativeAI, ChatOllama, etc.
"""

from __future__ import annotations

import json
from typing import Any, Type

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.llm.base import LLMProvider


class LangChainProvider(LLMProvider):
    """Thin adapter from our LLMProvider interface to any LangChain chat model."""

    def __init__(self, chat_model: BaseChatModel) -> None:
        self._model = chat_model

    async def generate(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
        json_mode: bool = False,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        messages: list[Any] = []
        effective_system = system_prompt or ""
        if json_mode:
            effective_system += (
                "\n\nIMPORTANT: Respond with valid JSON only. "
                "No markdown code fences, no extra text."
            )
        if effective_system.strip():
            messages.append(SystemMessage(content=effective_system))
        messages.append(HumanMessage(content=prompt))

        # Build per-call overrides via .bind()
        bind_kwargs: dict[str, Any] = {}
        if temperature is not None:
            bind_kwargs["temperature"] = temperature
        if max_tokens is not None:
            bind_kwargs["max_tokens"] = max_tokens

        model = self._model.bind(**bind_kwargs) if bind_kwargs else self._model
        response = await model.ainvoke(messages)
        return str(response.content)

    async def generate_structured(
        self,
        prompt: str,
        schema: Type[BaseModel],
        *,
        system_prompt: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> BaseModel:
        # Try LangChain's native structured output first (uses tool calling / JSON schema)
        try:
            structured_model = self._model.with_structured_output(schema)
            messages: list[Any] = []
            if system_prompt:
                messages.append(SystemMessage(content=system_prompt))
            messages.append(HumanMessage(content=prompt))
            result = await structured_model.ainvoke(messages)
            if isinstance(result, BaseModel):
                return result
        except (NotImplementedError, Exception):
            pass

        # Fallback: prompt-based JSON generation
        sys = system_prompt or ""
        sys += (
            f"\n\nRespond with valid JSON matching this schema:\n"
            f"{json.dumps(schema.model_json_schema(), indent=2)}"
        )
        raw = await self.generate(
            prompt,
            system_prompt=sys,
            json_mode=True,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        text = raw.strip()
        # Strip markdown code fences if present
        if text.startswith("```"):
            lines = text.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            text = "\n".join(lines)
        data = json.loads(text)
        return schema.model_validate(data)

    async def close(self) -> None:
        # LangChain models don't need explicit cleanup in most cases
        pass
