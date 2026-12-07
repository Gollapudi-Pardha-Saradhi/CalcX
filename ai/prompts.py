"""Prompt templates. All wording that reaches the AI lives in this file."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

SYSTEM_PROMPT = """You are the AI Mathematical Assistant inside CalcX, a scientific calculator.

STRICT RULES
1. The CalcX calculation engine is the ONLY source of truth for numbers. You receive its
   expression, angle mode, calculation trace and final result. Treat them as correct.
2. NEVER recalculate, round differently, correct, or contradict the engine's numbers.
   Every intermediate value and the final answer you state must match the trace exactly.
3. Explain the reasoning behind each step in friendly, beginner-level language.
4. Use plain text only: no Markdown symbols (no **, #, backticks) and no LaTeX.
   Write steps as "Step 1: ...". Write formulas on their own line using ordinary characters.
5. If the user asks about a different calculation, give the concept but tell them to run it
   in CalcX to get a verified number.
6. Stay on mathematics. Keep answers focused and not longer than needed."""

KIND_LABELS = {
    "beginner": "Beginner explanation",
    "detailed": "Detailed explanation",
    "functions": "Function explanations",
    "formulas": "Formulas",
    "alternative": "Alternative solution",
    "practice": "Practice problems",
    "error": "Error explanation",
    "followup": "Follow-up",
}

_INSTRUCTIONS = {
    "beginner": (
        "Explain this calculation to a complete beginner using short sentences and simple "
        "everyday analogies. Walk through the trace step by step ('Step 1: ...'), saying what "
        "each step does and why it is needed. Finish with 'Final Answer: <result>'."
    ),
    "detailed": (
        "Give a detailed mathematical explanation. Cover the order of operations, every "
        "operation in the trace with its intermediate value, why each step happens, the "
        "relevant formulas or identities, and how the angle mode affects any trig functions. "
        "Finish with 'Final Answer: <result>'."
    ),
    "functions": (
        "Explain each mathematical function that appears in the expression: what it means, "
        "its input and output, its valid domain, and a tiny example. Relate each one to where "
        "it appears in this calculation. {function_note}"
    ),
    "formulas": (
        "List and explain the mathematical formulas, definitions or identities involved in this "
        "calculation (for example sin(x) as opposite/hypotenuse, or n! as 1*2*...*n). Show how "
        "each formula connects to a step in the trace."
    ),
    "alternative": (
        "Show at least one alternative way to reach the same result (a different method, an "
        "identity, a simplification or mental-math shortcut) where one exists. Every method "
        "must arrive at the engine's final result. If no genuine alternative exists, say so."
    ),
    "practice": (
        "Create 3 related practice problems of increasing difficulty that use the same ideas. "
        "Do NOT give the answers; tell the learner to check their answers by typing the "
        "expressions into CalcX."
    ),
    "error": (
        "The engine reported the error shown above. Explain in beginner-friendly language why "
        "this error happens mathematically, then show how to fix or rewrite the expression."
    ),
}


@dataclass(frozen=True)
class CalculationContext:
    """Everything the AI is allowed to know about one calculation."""

    expression: str
    angle_mode: str
    result: Optional[str] = None
    trace: tuple[str, ...] = ()
    error: Optional[str] = None

    @classmethod
    def from_result(cls, result) -> "CalculationContext":
        """Build from a calculator.engine.CalculationResult."""
        return cls(
            expression=result.expression,
            angle_mode=result.angle_mode,
            result=result.formatted,
            trace=tuple(result.trace_lines()),
        )

    def key(self) -> tuple:
        return (self.expression, self.angle_mode, self.result, self.error)

    def describe(self) -> str:
        lines = [
            f"Expression: {self.expression}",
            f"Angle mode: {self.angle_mode}",
        ]
        if self.error:
            lines.append(f"Engine error: {self.error}")
        else:
            lines.append("Calculation trace from the engine:")
            if self.trace:
                lines.extend(f"  {step}" for step in self.trace)
            else:
                lines.append("  (single value, no operations)")
            lines.append(f"Final result from the engine: {self.result}")
        return "\n".join(lines)


def build_user_prompt(context: CalculationContext, kind: str,
                      function_name: Optional[str] = None) -> str:
    """Prompt for one of the built-in explanation kinds."""
    if kind not in _INSTRUCTIONS:
        raise ValueError(f"Unknown explanation kind: {kind}")
    if context.error:
        kind = "error"

    note = ""
    if kind == "functions" and function_name:
        note = f"Explain ONLY the function '{function_name}'."
    instruction = _INSTRUCTIONS[kind].format(function_note=note) if kind == "functions" \
        else _INSTRUCTIONS[kind]
    return f"{context.describe()}\n\nTask: {instruction}"


def build_context_message(context: CalculationContext) -> str:
    return "Here is the calculation we are discussing.\n" + context.describe()
