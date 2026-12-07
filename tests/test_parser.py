import ast

import pytest

from calculator.errors import (
    CalculatorError,
    EmptyExpressionError,
    ExpressionSyntaxError,
    ExpressionTooComplexError,
    UnsafeExpressionError,
)
from calculator.parser import MAX_EXPRESSION_LENGTH, normalize_expression, parse_expression


def unparse(text):
    return ast.unparse(parse_expression(text))


@pytest.mark.parametrize("text, expected", [
    ("5!", "factorial(5)"),
    ("(2+3)!", "factorial(2 + 3)"),
    ("sin(30)!", "factorial(sin(30))"),
    ("50%", "50 / 100"),
    ("2pi", "2 * pi"),
    ("3(4)", "3 * 4"),
    ("(1+2)(3+4)", "(1 + 2) * (3 + 4)"),
    ("2^3", "2 ** 3"),
    ("6\u00f73", "6 / 3"),
    ("2\u00d73", "2 * 3"),
    ("5\u22123", "5 - 3"),
    ("2\u03c0", "2 * pi"),
    ("\u221a144", "sqrt(144)"),
    ("\u221a(16+9)", "sqrt(16 + 9)"),
    ("SIN(30)", "sin(30)"),
    ("007+1", "7 + 1"),
])
def test_conveniences_are_translated(text, expected):
    assert unparse(text) == expected


def test_normalize_returns_python_source():
    assert normalize_expression("5!") == "factorial ( 5 )"


@pytest.mark.parametrize("text", ["", "   ", None])
def test_empty_input(text):
    with pytest.raises(EmptyExpressionError):
        parse_expression(text)


@pytest.mark.parametrize("text", ["2 +* 3", "(2+3", "2+3)", "5 5", "2.5.3", "!", "%5", "sin 30", "3 +"])
def test_malformed_expressions(text):
    with pytest.raises(CalculatorError):
        parse_expression(text)


@pytest.mark.parametrize("text", [
    "__import__('os').system('dir')",   # code execution attempt
    "open('secrets.txt')",
    "().__class__",
    "[1,2,3]",
    "lambda: 1",
    "'text'",
    "x + 1",
    "1 if 2 else 3",
    "2 == 2",
    "a.b",
])
def test_dangerous_or_unsupported_syntax_is_rejected(text):
    with pytest.raises(CalculatorError):
        parse_expression(text)


def test_unknown_function_is_unsafe():
    with pytest.raises(UnsafeExpressionError):
        parse_expression("open(5)")


def test_unknown_name_is_unsafe():
    with pytest.raises(UnsafeExpressionError):
        parse_expression("secret + 1")


def test_function_without_parentheses():
    with pytest.raises(ExpressionSyntaxError):
        parse_expression("sin + 1")


def test_too_long_expression():
    with pytest.raises(ExpressionTooComplexError):
        parse_expression("1+" * MAX_EXPRESSION_LENGTH)


def test_too_deeply_nested():
    with pytest.raises(ExpressionTooComplexError):
        parse_expression("-" * 40 + "1")


def test_huge_number_literal_rejected():
    with pytest.raises(ExpressionTooComplexError):
        parse_expression("1" * 40)
