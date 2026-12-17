"""Groq LLM inference service for GST-Memory AI."""

from __future__ import annotations

import logging
import os
from typing import Any

from groq import Groq

logger = logging.getLogger(__name__)

DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"


class LLMConfigurationError(RuntimeError):
    """Raised when the Groq API key is missing or placeholder."""


class LLMServiceError(RuntimeError):
    """Raised when the Groq inference request fails."""


class GroqLLMService:
    """Thin wrapper around Groq Chat Completions API."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        client_instance: Any | None = None,
    ) -> None:
        raw_key = api_key if api_key is not None else os.getenv("GROQ_API_KEY")
        self.api_key = raw_key.strip() if raw_key and raw_key.strip() else None
        self.model = (model or os.getenv("GROQ_MODEL") or DEFAULT_GROQ_MODEL).strip()
        self._client = client_instance

    def is_configured(self) -> bool:
        if self._client is not None:
            return True
        return bool(self.api_key and self.api_key != "your_groq_api_key_here")

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        if not self.is_configured():
            raise LLMConfigurationError(
                "GROQ_API_KEY is not configured. Add GROQ_API_KEY to your .env file "
                "(or enter it in the sidebar) to enable Groq LLM reasoning."
            )
        self._client = Groq(api_key=self.api_key)
        return self._client

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> str:
        """Run a chat completion via Groq and return assistant text."""
        client = self._get_client()
        try:
            completion = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            content = completion.choices[0].message.content
            if not content:
                raise LLMServiceError("Groq returned an empty completion.")
            return content.strip()
        except LLMConfigurationError:
            raise
        except Exception as exc:
            logger.warning("Groq inference failed: %s", exc)
            raise LLMServiceError(f"Groq API error ({self.model}): {exc}") from exc
