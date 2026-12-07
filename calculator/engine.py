"""The calculation engine - the single source of truth for every number.

It walks a validated AST (see parser.py), computes the value and records a
step-by-step trace. The AI layer only ever *reads* this output.
"""

from __future__ import annotations

import ast
import math
from dataclasses import dataclass
from typing import Union

from .errors import (
    CalculationOverflowError,
    CalculatorError,
    DivisionByZeroError,
    ExpressionTooComplexError,
    UnsafeExpressionError,
)
from .parser import parse_expression
from .scientific import (
    CONSTANTS,
    DEG,
    VALID_ANGLE_MODES,
    ScientificFunctions,
    power,
)

Number = Union[int, float]

MIN_PRECISION = 0
MAX_PRECISION = 15


def format_number(value: Number, precision: int = 10, scientific: bool = False) -> str:
    """Format a number for display. Internal precision is never reduced."""
    if isinstance(value, bool):
        value = int(value)
    if isinstance(value, int) and not scientific and abs(value) < 10**15:
        return str(value)

    value = float(value)
    if value == 0:
        return "0"
    if value.is_integer() and abs(value) < 1e15 and not scientific:
        return str(int(value))

    magnitude = abs(value)
    if scientific or magnitude >= 1e15 or magnitude < 1e-6:
        text = f"{value:.{precision}e}"
        mantissa, exponent = text.split("e")
        if "." in mantissa:
            mantissa = mantissa.rstrip("0").rstrip(".")
        return f"{mantissa}e{int(exponent):+d}"

    text = f"{value:.{precision}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


@dataclass(frozen=True)
class TraceStep:
    index: int
    description: str  # e.g. "sin(30) = 0.5"
    value: Number

    def __str__(self) -> str:
        return f"{self.index}. {self.description}"


@dataclass(frozen=True)
class CalculationResult:
    expression: str          # what the user typed (trimmed)
    normalized: str          # Python form that was evaluated
    value: Number            # full-precision value
    formatted: str           # display string
    angle_mode: str
    trace: tuple[TraceStep, ...]

    def trace_lines(self) -> list[str]:
        return [str(step) for step in self.trace]


_SYMBOLS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.Pow: "**"}


class _Evaluator:
    """Walks the AST. Only whitelisted node types ever reach this class."""

    def __init__(self, functions: ScientificFunctions, fmt) -> None:
        self.functions = functions
        self.fmt = fmt
        self.steps: list[TraceStep] = []

    # -- helpers --------------------------------------------------------
    def _record(self, description: str, value: Number) -> None:
        self.steps.append(TraceStep(len(self.steps) + 1, description, value))

    def _label(self, node: ast.AST, value: Number, wrap_negative: bool = False) -> str:
        if isinstance(node, ast.Name):
            return node.id
        text = self.fmt(value)
        return f"({text})" if wrap_negative and value < 0 else text

    @staticmethod
    def _check(value: Number) -> Number:
        if isinstance(value, float) and not math.isfinite(value):
            raise CalculationOverflowError("The result is too large to calculate")
        if isinstance(value, int) and value.bit_length() > 1024:
            raise CalculationOverflowError("The result is too large to calculate")
        return value

    # -- main dispatcher ------------------------------------------------
    def visit(self, node: ast.AST) -> Number:
        if isinstance(node, ast.Expression):
            return self.visit(node.body)
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return CONSTANTS[node.id]
        if isinstance(node, ast.UnaryOp):
            return self._unary(node)
        if isinstance(node, ast.BinOp):
            return self._binary(node)
        if isinstance(node, ast.Call):
            return self._call(node)
        raise UnsafeExpressionError(f"Unsupported syntax ({type(node).__name__})")

    def _unary(self, node: ast.UnaryOp) -> Number:
        value = self.visit(node.operand)
        is_minus = isinstance(node.op, ast.USub)
        result = -value if is_minus else +value
        if not isinstance(node.operand, (ast.Constant, ast.Name)):
            sign = "-" if is_minus else "+"
            self._record(f"{sign}({self.fmt(value)}) = {self.fmt(result)}", result)
        return result

    def _binary(self, node: ast.BinOp) -> Number:
        left = self.visit(node.left)
        right = self.visit(node.right)
        op = type(node.op)

        try:
            if op is ast.Add:
                result = left + right
            elif op is ast.Sub:
                result = left - right
            elif op is ast.Mult:
                result = left * right
            elif op is ast.Div:
                if right == 0:
                    raise DivisionByZeroError("Division by zero is undefined")
                result = left / right
            else:  # ast.Pow
                result = power(left, right)
        except OverflowError as exc:
            raise CalculationOverflowError("The result is too large to calculate") from exc

        result = self._check(result)
        symbol = _SYMBOLS[op]
        l_text = self._label(node.left, left, wrap_negative=True)
        r_text = self._label(node.right, right, wrap_negative=True)
        joiner = symbol if symbol == "**" else f" {symbol} "
        self._record(f"{l_text}{joiner}{r_text} = {self.fmt(result)}", result)
        return result

    def _call(self, node: ast.Call) -> Number:
        name = node.func.id  # validated as a whitelisted Name
        args = [self.visit(arg) for arg in node.args]
        result = self._check(self.functions.call(name, args))
        labels = ", ".join(self._label(n, v) for n, v in zip(node.args, args))
        if name == "factorial":
            description = f"{labels}! = {self.fmt(result)}"
        else:
            description = f"{name}({labels}) = {self.fmt(result)}"
        self._record(description, result)
        return result


class CalculatorEngine:
    """Public API used by the GUI, the database layer and the AI layer."""

    def __init__(self, angle_mode: str = DEG, precision: int = 10,
                 scientific: bool = False) -> None:
        self.angle_mode = angle_mode
        self.precision = precision
        self.scientific = scientific

    # -- validated properties ------------------------------------------
    @property
    def angle_mode(self) -> str:
        return self._angle_mode

    @angle_mode.setter
    def angle_mode(self, mode: str) -> None:
        if mode not in VALID_ANGLE_MODES:
            raise ValueError(f"angle_mode must be one of {VALID_ANGLE_MODES}")
        self._angle_mode = mode

    @property
    def precision(self) -> int:
        return self._precision

    @precision.setter
    def precision(self, value: int) -> None:
        self._precision = max(MIN_PRECISION, min(MAX_PRECISION, int(value)))

    # -- API --------------------------------------------------------------
    def format(self, value: Number) -> str:
        return format_number(value, self.precision, self.scientific)

    def evaluate(self, expression: str) -> CalculationResult:
        """Evaluate text. Raises a CalculatorError subclass on any problem."""
        tree = parse_expression(expression)
        evaluator = _Evaluator(ScientificFunctions(self.angle_mode), self.format)
        try:
            value = evaluator.visit(tree)
        except RecursionError as exc:
            raise ExpressionTooComplexError("The expression is too complex") from exc
        except CalculatorError:
            raise
        except ZeroDivisionError as exc:
            raise DivisionByZeroError("Division by zero is undefined") from exc
        except OverflowError as exc:
            raise CalculationOverflowError("The result is too large to calculate") from exc

        return CalculationResult(
            expression=expression.strip(),
            normalized=ast.unparse(tree),
            value=value,
            formatted=self.format(value),
            angle_mode=self.angle_mode,
            trace=tuple(evaluator.steps),
        )
