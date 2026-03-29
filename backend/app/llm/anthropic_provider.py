"""Anthropic LLM provider implementation."""

from __future__ import annotations

import json
from typing import Any, Type

from pydantic import BaseModel

from app.llm.base import LLMProvider


class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514", temperature: float = 0.2, max_tokens: int = 4096) -> None:
        from anthropic import AsyncAnthropic
        self._client = AsyncAnthropic(api_key=api_key)
        self._model = model
        self._default_temperature = temperature
        self._default_max_tokens = max_tokens

    async def generate(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
        json_mode: bool = False,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        kwargs: dict[str, Any] = {
            "model": self._model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature if temperature is not None else self._default_temperature,
            "max_tokens": max_tokens or self._default_max_tokens,
        }
        if system_prompt:
            sys_content = system_prompt
            if json_mode:
                sys_content += "\n\nIMPORTANT: Respond with valid JSON only. No markdown code fences."
            kwargs["system"] = sys_content
        elif json_mode:
            kwargs["system"] = "Respond with valid JSON only. No markdown code fences."

        response = await self._client.messages.create(**kwargs)
        return response.content[0].text

    async def generate_structured(
        self,
        prompt: str,
        schema: Type[BaseModel],
        *,
        system_prompt: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> BaseModel:
        sys = system_prompt or ""
        sys += f"\n\nRespond with valid JSON matching this schema:\n{json.dumps(schema.model_json_schema(), indent=2)}"

        raw = await self.generate(prompt, system_prompt=sys, json_mode=True, temperature=temperature, max_tokens=max_tokens)
        # Strip possible markdown code fences
        text = raw.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            text = "\n".join(lines)
        data = json.loads(text)
        return schema.model_validate(data)

    async def close(self) -> None:
        await self._client.close()
