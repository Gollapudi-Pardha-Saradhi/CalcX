"""AI layer: prompts + OpenAI client. It explains results; it never computes them."""

from .explanation import AIExplainer, AIServiceError
from .prompts import CalculationContext

__all__ = ["AIExplainer", "AIServiceError", "CalculationContext"]
