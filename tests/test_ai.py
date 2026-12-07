"""AI layer tests. They use a fake client, so no network or API key is needed."""

from types import SimpleNamespace

import httpx
import openai
import pytest

from ai import AIExplainer, AIServiceError, CalculationContext
from ai.prompts import SYSTEM_PROMPT, build_user_prompt
from calculator import CalculatorEngine
from config import OpenAIConfig


CONFIG = OpenAIConfig(
    api_key="sk-test",
    model="test-model",
    base_url="http://localhost:11434/v1",
)

REQUEST = httpx.Request(
    "POST",
    "http://localhost:11434/v1/chat/completions",
)


def _response(status):
    return httpx.Response(status, request=REQUEST)


class FakeClient:
    """Mimics client.chat.completions.create(...)."""

    def __init__(self, reply="Step 1: ...", error=None):
        self.reply = reply
        self.error = error
        self.calls = []

        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self._create)
        )

    def _create(self, **kwargs):
        self.calls.append(kwargs)

        if self.error:
            raise self.error

        message = SimpleNamespace(content=self.reply)

        return SimpleNamespace(
            choices=[SimpleNamespace(message=message)]
        )


@pytest.fixture
def context():
    result = CalculatorEngine("DEG").evaluate(
        "sin(30) + cos(60)"
    )
    return CalculationContext.from_result(result)


def test_prompt_contains_expression_trace_mode_and_result(context):
    prompt = build_user_prompt(context, "beginner")

    for expected in (
        "sin(30) + cos(60)",
        "DEG",
        "1. sin(30) = 0.5",
        "3. 0.5 + 0.5 = 1",
        "Final result from the engine: 1",
    ):
        assert expected in prompt


def test_system_prompt_forbids_changing_numbers():
    assert "NEVER recalculate" in SYSTEM_PROMPT
    assert "only source of truth" in SYSTEM_PROMPT.lower()


def test_error_context_always_uses_the_error_prompt():
    ctx = CalculationContext(
        "1/0",
        "DEG",
        error="Division by zero is undefined",
    )

    prompt = build_user_prompt(ctx, "beginner")

    assert "Division by zero is undefined" in prompt
    assert "error" in prompt.lower()


def test_unknown_kind_rejected(context):
    with pytest.raises(ValueError):
        build_user_prompt(context, "nonsense")


def test_explain_returns_text_and_sends_only_this_calculation(context):
    client = FakeClient("Step 1: sin(30) is 0.5.")

    text = AIExplainer(CONFIG, client).explain(
        context,
        "beginner",
    )

    assert text.startswith("Step 1")

    sent = client.calls[0]

    assert sent["model"] == "test-model"
    assert [m["role"] for m in sent["messages"]] == [
        "system",
        "user",
    ]
    assert "sin(30) + cos(60)" in sent["messages"][1]["content"]


def test_followup_remembers_previous_answer(context):
    client = FakeClient(
        "Because the sine of 30 degrees is one half."
    )

    explainer = AIExplainer(CONFIG, client)

    explainer.explain(context, "beginner")
    explainer.ask_followup(
        context,
        "Why is sin(30) 0.5?",
    )

    roles = [
        m["role"] for m in client.calls[1]["messages"]
    ]

    assert roles.count("assistant") == 1
    assert (
        client.calls[1]["messages"][-1]["content"]
        == "Why is sin(30) 0.5?"
    )


def test_conversation_resets_when_calculation_changes(context):
    client = FakeClient()
    explainer = AIExplainer(CONFIG, client)

    explainer.explain(context, "beginner")

    other = CalculationContext.from_result(
        CalculatorEngine("DEG").evaluate("5!")
    )

    explainer.explain(other, "beginner")

    assert [
        m["role"] for m in client.calls[1]["messages"]
    ] == ["system", "user"]


def test_empty_followup_rejected(context):
    with pytest.raises(AIServiceError):
        AIExplainer(CONFIG, FakeClient()).ask_followup(
            context,
            "   ",
        )


def test_missing_ai_configuration_gives_friendly_error(context):
    explainer = AIExplainer(
        OpenAIConfig(api_key="", model="m")
    )

    assert not explainer.is_configured

    with pytest.raises(
        AIServiceError,
        match="configuration is missing",
    ):
        explainer.explain(context, "beginner")


def test_placeholder_key_counts_as_missing():
    config = OpenAIConfig(
        api_key="your_openai_api_key_here",
        model="m",
    )

    assert not AIExplainer(config).is_configured


@pytest.mark.parametrize(
    "error, expected",
    [
        (
            openai.APIConnectionError(request=REQUEST),
            "ollama is running",
        ),
        (
            openai.APITimeoutError(request=REQUEST),
            "timed out",
        ),
        (
            openai.AuthenticationError(
                "bad key",
                response=_response(401),
                body=None,
            ),
            "check your configuration",
        ),
        (
            openai.RateLimitError(
                "slow down",
                response=_response(429),
                body=None,
            ),
            "rate limit",
        ),
        (
            openai.NotFoundError(
                "no model",
                response=_response(404),
                body=None,
            ),
            "model",
        ),
        (
            openai.InternalServerError(
                "boom",
                response=_response(500),
                body=None,
            ),
            "500",
        ),
        (
            RuntimeError("something odd"),
            "Unexpected",
        ),
    ],
)
def test_api_failures_become_friendly_errors(
    context,
    error,
    expected,
):
    explainer = AIExplainer(
        CONFIG,
        FakeClient(error=error),
    )

    with pytest.raises(AIServiceError) as info:
        explainer.explain(context, "beginner")

    assert expected.lower() in str(info.value).lower()


def test_empty_ai_reply_is_an_error(context):
    explainer = AIExplainer(
        CONFIG,
        FakeClient(reply="   "),
    )

    with pytest.raises(AIServiceError):
        explainer.explain(context, "beginner")
