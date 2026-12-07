"""Custom exceptions for the calculation engine.

Every message is written for end users, so the GUI can display it directly.
All of them inherit from CalculatorError, so the GUI can catch one type.
"""


class CalculatorError(Exception):
    """Base class for all expected calculator problems."""


class EmptyExpressionError(CalculatorError):
    """The user pressed '=' with nothing typed."""


class ExpressionSyntaxError(CalculatorError):
    """Malformed expression (unbalanced parentheses, '2 +* 3', ...)."""


class UnsafeExpressionError(CalculatorError):
    """Syntax or names that are not on the whitelist."""


class ExpressionTooComplexError(CalculatorError):
    """Expression exceeds the length / depth / node limits."""


class MathDomainError(CalculatorError):
    """Input outside a function's domain (sqrt(-1), log(0), ...)."""


class DivisionByZeroError(CalculatorError):
    """Division by zero."""


class CalculationOverflowError(CalculatorError):
    """Result is too large to represent."""
