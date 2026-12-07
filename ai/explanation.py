
"""AI client wrapper for CalcX.

Responsibilities:
  * Send the selected calculation context when explaining calculations.
  * Maintain short-term conversation memory for follow-up questions.
  * Restore conversation memory from saved MySQL messages.
  * Convert AI/network failures into friendly AIServiceError messages.
"""

from __future__ import annotations

import logging
import threading
from typing import Any, Optional

from config import OpenAIConfig

from .prompts import (
    SYSTEM_PROMPT,
    CalculationContext,
    build_context_message,
    build_user_prompt,
)

logger = logging.getLogger(__name__)

MAX_HISTORY_MESSAGES = 12


class AIServiceError(Exception):
    """Raised with a message that is safe to show to the user."""


class AIExplainer:

    def __init__(
        self,
        config: OpenAIConfig,
        client: Optional[Any] = None,
    ) -> None:

        self._config = config
        self._client = client

        self._lock = threading.Lock()
        self._context: Optional[CalculationContext] = None
        self._history: list[dict[str, str]] = []

    # --------------------------------------------------------- configuration

    @property
    def is_configured(self) -> bool:

        key = self._config.api_key

        return bool(key) and not key.startswith("your_")

    def _get_client(self):

        if self._client is not None:
            return self._client

        if not self.is_configured:
            raise AIServiceError(
                "AI configuration is missing. Check your .env file."
            )

        try:
            from openai import OpenAI

        except ImportError as exc:
            raise AIServiceError(
                "The 'openai' package is not installed."
            ) from exc

        self._client = OpenAI(
            api_key=self._config.api_key,
            base_url=self._config.base_url,
            timeout=self._config.timeout,
            max_retries=2,
        )

        return self._client

    # ------------------------------------------------------ conversation state

    def reset(self) -> None:

        """Clear the current conversation memory."""

        with self._lock:
            self._context = None
            self._history = []

    def load_history(
        self,
        messages: list[dict[str, str]],
    ) -> None:

        """Restore a saved conversation from database messages."""

        restored: list[dict[str, str]] = []

        for message in messages:

            role = message.get("role", "")
            content = message.get("content", "")

            if role not in ("user", "assistant"):
                continue

            if not isinstance(content, str) or not content.strip():
                continue

            restored.append(
                {
                    "role": role,
                    "content": content,
                }
            )

        with self._lock:
            self._context = None
            self._history = restored[-MAX_HISTORY_MESSAGES:]

    def _switch_context(
        self,
        context: CalculationContext,
    ) -> None:

        if (
            self._context is None
            or self._context.key() != context.key()
        ):

            self._context = context
            self._history = []

    # ------------------------------------------------------------- public API

    def explain(
        self,
        context: CalculationContext,
        kind: str,
        function_name: Optional[str] = None,
    ) -> str:

        prompt = build_user_prompt(
            context,
            kind,
            function_name,
        )

        with self._lock:
            self._switch_context(context)
            messages = self._build_messages(prompt)

        reply = self._complete(messages)

        with self._lock:
            self._remember(prompt, reply)

        return reply

    def ask_followup(
        self,
        context: CalculationContext,
        question: str,
    ) -> str:

        question = question.strip()

        if not question:
            raise AIServiceError(
                "Please type a question first."
            )

        with self._lock:

            self._switch_context(context)

            messages = [
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": build_context_message(context),
                },
                *self._history[-MAX_HISTORY_MESSAGES:],
                {
                    "role": "user",
                    "content": question,
                },
            ]

        reply = self._complete(messages)

        with self._lock:
            self._remember(question, reply)

        return reply

    def ask_general(self, question: str) -> str:

        question = question.strip()

        if not question:
            raise AIServiceError(
                "Please type a question first."
            )

        with self._lock:
            messages = self._build_messages(question)

        reply = self._complete(messages)

        with self._lock:
            self._remember(question, reply)

        return reply

    # --------------------------------------------------------------- internals

    def _build_messages(
        self,
        prompt: str,
    ) -> list[dict[str, str]]:

        return [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            *self._history[-MAX_HISTORY_MESSAGES:],
            {
                "role": "user",
                "content": prompt,
            },
        ]

    def _remember(
        self,
        user_text: str,
        reply: str,
    ) -> None:

        self._history.extend(
            [
                {
                    "role": "user",
                    "content": user_text,
                },
                {
                    "role": "assistant",
                    "content": reply,
                },
            ]
        )

        self._history = self._history[-MAX_HISTORY_MESSAGES:]

    def _complete(
        self,
        messages: list[dict[str, str]],
    ) -> str:

        client = self._get_client()

        try:

            response = client.chat.completions.create(
                model=self._config.model,
                messages=messages,
                max_completion_tokens=1400,
            )

            text = response.choices[0].message.content

        except AIServiceError:
            raise

        except Exception as exc:  # noqa: BLE001
            raise self._translate_error(exc) from exc

        if not text or not text.strip():
            raise AIServiceError(
                "The AI returned an empty answer. Please try again."
            )

        return text.strip()

    # ---------------------------------------------------------- error handling

    @staticmethod
    def _translate_error(
        exc: Exception,
    ) -> AIServiceError:

        logger.warning(
            "AI request failed: %r",
            exc,
        )

        try:
            import openai

        except ImportError:
            return AIServiceError(
                "AI request failed. Please try again."
            )

        if isinstance(exc, openai.APITimeoutError):
            return AIServiceError(
                "The AI request timed out. Check your connection and retry."
            )

        if isinstance(exc, openai.APIConnectionError):
            return AIServiceError(
                "Cannot reach the AI service. Check that Ollama is running."
            )

        if isinstance(exc, openai.AuthenticationError):
            return AIServiceError(
                "AI authentication failed. Check your configuration."
            )

        if isinstance(exc, openai.PermissionDeniedError):
            return AIServiceError(
                "The AI service does not have access to this model."
            )

        if isinstance(exc, openai.RateLimitError):
            return AIServiceError(
                "The AI service rate limit was reached. Wait a moment and retry."
            )

        if isinstance(exc, openai.NotFoundError):
            return AIServiceError(
                "AI model not found. Check OPENAI_MODEL in .env."
            )

        if isinstance(exc, openai.APIStatusError):
            return AIServiceError(
                f"AI service error (status {exc.status_code}). Try again later."
            )

        return AIServiceError(
            "Unexpected AI error. Please try again."
        )
