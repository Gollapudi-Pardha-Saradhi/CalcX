"""Scientific functions with DEG/RAD support.

The engine never calls ``math`` directly for user-facing functions; it goes
through ScientificFunctions so that angle mode and domain checks live in
exactly one place.
"""

from __future__ import annotations

import math
from typing import Callable, Sequence, Union

from .errors import (
    CalculationOverflowError,
    CalculatorError,
    DivisionByZeroError,
    ExpressionSyntaxError,
    MathDomainError,
    UnsafeExpressionError,
)

Number = Union[int, float]

DEG = "DEG"
RAD = "RAD"
VALID_ANGLE_MODES = (DEG, RAD)

CONSTANTS: dict[str, float] = {"pi": math.pi, "e": math.e}

MAX_FACTORIAL = 170  # 171! overflows a 64-bit float

# name -> number of arguments. This is also the WHITELIST of allowed functions.
FUNCTION_ARITY: dict[str, int] = {
    "sin": 1, "cos": 1, "tan": 1,
    "asin": 1, "acos": 1, "atan": 1,
    "sinh": 1, "cosh": 1, "tanh": 1,
    "log": 1, "ln": 1,
    "sqrt": 1, "cbrt": 1,
    "square": 1, "cube": 1,
    "abs": 1, "exp": 1, "factorial": 1,
    "pow": 2,
}
FUNCTION_NAMES = frozenset(FUNCTION_ARITY)


def snap(value: float) -> float:
    """Remove floating-point noise from trigonometric results.

    sin(30 degrees) is 0.49999999999999994 in raw floating point.
    Rounding to 14 significant digits gives the expected 0.5, and values
    like 6e-17 (really zero) are snapped to 0.0.
    """
    if not math.isfinite(value):
        return value
    if abs(value) < 1e-14:
        return 0.0
    return float(f"{value:.14g}")


def _is_whole(value: Number) -> bool:
    return isinstance(value, int) or float(value).is_integer()


def power(base: Number, exponent: Number) -> Number:
    """Safe exponentiation used by both ``**`` and ``pow()``."""
    if base == 0 and exponent < 0:
        raise DivisionByZeroError("Zero cannot be raised to a negative power")
    if base != 0 and abs(base) != 1 and abs(exponent) > 1_000_000:
        raise CalculationOverflowError("The result is too large to calculate")
    if base < 0 and not _is_whole(exponent):
        raise MathDomainError(
            "A negative number raised to a fractional power is not a real number"
        )
    if abs(base) > 1 and abs(exponent) * math.log2(abs(base)) > 1000:
        raise CalculationOverflowError("The result is too large to calculate")
    try:
        result = base ** exponent
    except OverflowError as exc:
        raise CalculationOverflowError("The result is too large to calculate") from exc
    except ZeroDivisionError as exc:
        raise DivisionByZeroError("Division by zero is undefined") from exc
    if isinstance(result, complex):
        raise MathDomainError("The result is not a real number")
    return result


def factorial(value: Number) -> int:
    if isinstance(value, float):
        if not value.is_integer():
            raise MathDomainError(
                "Factorial is only defined for non-negative whole numbers"
            )
        value = int(value)
    if value < 0:
        raise MathDomainError("Factorial is not defined for negative numbers")
    if value > MAX_FACTORIAL:
        raise CalculationOverflowError(
            f"Factorial input is too large (maximum is {MAX_FACTORIAL})"
        )
    return math.factorial(value)


class ScientificFunctions:
    """All callable functions, aware of the current angle mode."""

    def __init__(self, angle_mode: str = DEG) -> None:
        if angle_mode not in VALID_ANGLE_MODES:
            raise ValueError(f"angle_mode must be one of {VALID_ANGLE_MODES}")
        self.angle_mode = angle_mode
        self._table: dict[str, Callable[..., Number]] = {
            "sin": self.sin, "cos": self.cos, "tan": self.tan,
            "asin": self.asin, "acos": self.acos, "atan": self.atan,
            "sinh": self.sinh, "cosh": self.cosh, "tanh": self.tanh,
            "log": self.log, "ln": self.ln,
            "sqrt": self.sqrt, "cbrt": self.cbrt,
            "square": self.square, "cube": self.cube,
            "abs": abs, "exp": math.exp, "factorial": factorial,
            "pow": power,
        }

    # ---- angle helpers -------------------------------------------------
    def _to_radians(self, x: Number) -> float:
        return math.radians(x) if self.angle_mode == DEG else float(x)

    def _from_radians(self, x: float) -> float:
        return math.degrees(x) if self.angle_mode == DEG else x

    # ---- trigonometry --------------------------------------------------
    def sin(self, x: Number) -> float:
        return snap(math.sin(self._to_radians(x)))

    def cos(self, x: Number) -> float:
        return snap(math.cos(self._to_radians(x)))

    def tan(self, x: Number) -> float:
        if self.angle_mode == DEG:
            undefined = (x - 90) % 180 == 0
        else:
            undefined = abs(math.cos(x)) < 1e-15
        if undefined:
            raise MathDomainError("tan is undefined at this angle (90 degrees + k*180)")
        return snap(math.tan(self._to_radians(x)))

    def asin(self, x: Number) -> float:
        if not -1 <= x <= 1:
            raise MathDomainError("asin is only defined for values between -1 and 1")
        return snap(self._from_radians(math.asin(x)))

    def acos(self, x: Number) -> float:
        if not -1 <= x <= 1:
            raise MathDomainError("acos is only defined for values between -1 and 1")
        return snap(self._from_radians(math.acos(x)))

    def atan(self, x: Number) -> float:
        return snap(self._from_radians(math.atan(x)))

    # ---- hyperbolic ----------------------------------------------------
    @staticmethod
    def sinh(x: Number) -> float:
        return math.sinh(x)

    @staticmethod
    def cosh(x: Number) -> float:
        return math.cosh(x)

    @staticmethod
    def tanh(x: Number) -> float:
        return math.tanh(x)

    # ---- logs, roots, powers ------------------------------------------
    @staticmethod
    def log(x: Number) -> float:
        if x <= 0:
            raise MathDomainError("log is only defined for positive numbers")
        return math.log10(x)

    @staticmethod
    def ln(x: Number) -> float:
        if x <= 0:
            raise MathDomainError("ln is only defined for positive numbers")
        return math.log(x)

    @staticmethod
    def sqrt(x: Number) -> float:
        if x < 0:
            raise MathDomainError(
                "Cannot take the square root of a negative number in real-number mode"
            )
        return math.sqrt(x)

    @staticmethod
    def cbrt(x: Number) -> float:
        root = math.cbrt(x) if hasattr(math, "cbrt") else math.copysign(abs(x) ** (1 / 3), x)
        return snap(root)

    @staticmethod
    def square(x: Number) -> Number:
        return x * x

    @staticmethod
    def cube(x: Number) -> Number:
        return x * x * x

    # ---- dispatcher ----------------------------------------------------
    def call(self, name: str, args: Sequence[Number]) -> Number:
        func = self._table.get(name)
        if func is None:
            raise UnsafeExpressionError(f"Unknown function '{name}'")

        expected = FUNCTION_ARITY[name]
        if len(args) != expected:
            plural = "" if expected == 1 else "s"
            raise ExpressionSyntaxError(
                f"{name}() expects {expected} argument{plural}, got {len(args)}"
            )

        try:
            result = func(*args)
        except CalculatorError:
            raise
        except ZeroDivisionError as exc:
            raise DivisionByZeroError("Division by zero is undefined") from exc
        except OverflowError as exc:
            raise CalculationOverflowError("The result is too large to calculate") from exc
        except ValueError as exc:
            raise MathDomainError(f"Invalid input for {name}()") from exc

        if isinstance(result, float) and not math.isfinite(result):
            raise CalculationOverflowError("The result is too large to calculate")
        return result
