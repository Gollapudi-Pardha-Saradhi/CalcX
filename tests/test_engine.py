import math

import pytest

from calculator import CalculatorEngine, Memory, format_number
from calculator.errors import (
    CalculationOverflowError,
    CalculatorError,
    DivisionByZeroError,
    EmptyExpressionError,
    MathDomainError,
)


@pytest.fixture
def engine():
    return CalculatorEngine(angle_mode="DEG")


def value(engine, text):
    return engine.evaluate(text).value


# ---- the required spec cases ------------------------------------------------
@pytest.mark.parametrize("text, expected", [
    ("10 + 20", 30),
    ("sqrt(144)", 12),
    ("sin(30)", 0.5),
    ("cos(60)", 0.5),
    ("log(100)", 2),
    ("5!", 120),
    ("(25 * 4) / 2", 50),
    ("sin(30) + cos(60)", 1),
    ("sqrt(144) + 5**2", 37),
    ("log(100) + ln(e)", 3),
    ("5! + 10", 130),
])
def test_required_examples(engine, text, expected):
    assert value(engine, text) == pytest.approx(expected)


# ---- precedence and parentheses ---------------------------------------------
@pytest.mark.parametrize("text, expected", [
    ("2 + 3 * 4", 14),
    ("(2 + 3) * 4", 20),
    ("2 ** 3 ** 2", 512),
    ("-2 ** 2", -4),
    ("(-2) ** 2", 4),
    ("10 - 4 - 3", 3),
    ("100 / 10 / 5", 2),
    ("2 * (3 + (4 - 1)) ", 12),
])
def test_precedence_and_parentheses(engine, text, expected):
    assert value(engine, text) == pytest.approx(expected)


# ---- DEG / RAD ----------------------------------------------------------------
def test_deg_vs_rad_sine():
    assert CalculatorEngine("DEG").evaluate("sin(90)").value == pytest.approx(1)
    assert CalculatorEngine("RAD").evaluate("sin(pi/2)").value == pytest.approx(1)
    assert CalculatorEngine("RAD").evaluate("sin(90)").value == pytest.approx(math.sin(90))


def test_rad_trig_snaps_float_noise():
    rad = CalculatorEngine("RAD")
    assert rad.evaluate("sin(pi)").value == 0
    assert rad.evaluate("cos(pi)").value == pytest.approx(-1)


def test_deg_trig_exact_values():
    deg = CalculatorEngine("DEG")
    assert deg.evaluate("cos(90)").value == 0
    assert deg.evaluate("tan(45)").value == pytest.approx(1)
    assert deg.evaluate("sin(180)").value == 0


def test_inverse_trig_returns_degrees_in_deg_mode():
    assert CalculatorEngine("DEG").evaluate("asin(0.5)").value == pytest.approx(30)
    assert CalculatorEngine("DEG").evaluate("acos(0.5)").value == pytest.approx(60)
    assert CalculatorEngine("DEG").evaluate("atan(1)").value == pytest.approx(45)
    assert CalculatorEngine("RAD").evaluate("asin(1)").value == pytest.approx(math.pi / 2)


def test_switching_mode_changes_result():
    eng = CalculatorEngine("DEG")
    deg = eng.evaluate("sin(30)").value
    eng.angle_mode = "RAD"
    assert eng.evaluate("sin(30)").value != pytest.approx(deg)


def test_invalid_angle_mode_rejected():
    with pytest.raises(ValueError):
        CalculatorEngine("GRAD")


def test_hyperbolic_functions(engine):
    assert value(engine, "sinh(0)") == 0
    assert value(engine, "cosh(0)") == 1
    assert value(engine, "tanh(0)") == 0


# ---- other functions and constants --------------------------------------------------
@pytest.mark.parametrize("text, expected", [
    ("cbrt(27)", 3), ("cbrt(-8)", -2), ("abs(-5)", 5), ("exp(0)", 1),
    ("square(7)", 49), ("cube(3)", 27), ("pow(2, 10)", 1024),
    ("2pi", 2 * math.pi), ("e", math.e), ("ln(e)", 1), ("log(1000)", 3),
    ("50%", 0.5), ("200 * 10%", 20), ("1e3", 1000), ("1/3 + 2/3", 1),
    ("\u221a144", 12), ("3(4)", 12), ("0! ", 1), ("(2+3)!", 120),
])
def test_more_functions(engine, text, expected):
    assert value(engine, text) == pytest.approx(expected)


# ---- errors ----------------------------------------------------------------------
@pytest.mark.parametrize("text", ["1/0", "5/(3-3)", "0**-1"])
def test_division_by_zero(engine, text):
    with pytest.raises(DivisionByZeroError):
        engine.evaluate(text)


@pytest.mark.parametrize("text", ["log(0)", "log(-5)", "ln(0)", "ln(-1)", "sqrt(-4)",
                                  "asin(2)", "acos(-2)", "(-8)**(1/3)", "tan(90)",
                                  "(-1)!", "3.5!"])
def test_domain_errors(engine, text):
    with pytest.raises(MathDomainError):
        engine.evaluate(text)


@pytest.mark.parametrize("text", ["171!", "10**1000", "9**9**9", "exp(1000)"])
def test_overflow_errors(engine, text):
    with pytest.raises(CalculationOverflowError):
        engine.evaluate(text)


@pytest.mark.parametrize("text", ["", "   ", "2 +* 3", "(2+3", "sin()", "sin(1,2)",
                                  "__import__('os')", "foo(1)", "x", "sin"])
def test_invalid_expressions_raise_calculator_error(engine, text):
    with pytest.raises(CalculatorError):
        engine.evaluate(text)


def test_empty_expression_error_type(engine):
    with pytest.raises(EmptyExpressionError):
        engine.evaluate("")


# ---- trace -------------------------------------------------------------------------
def test_trace_matches_spec_example(engine):
    result = engine.evaluate("sqrt(144) + 5**2")
    assert result.trace_lines() == ["1. sqrt(144) = 12", "2. 5**2 = 25", "3. 12 + 25 = 37"]
    assert result.formatted == "37"


def test_trace_for_trig_example(engine):
    result = engine.evaluate("sin(30) + cos(60)")
    assert result.trace_lines() == ["1. sin(30) = 0.5", "2. cos(60) = 0.5", "3. 0.5 + 0.5 = 1"]
    assert result.angle_mode == "DEG"


def test_trace_for_factorial_and_nested(engine):
    assert engine.evaluate("5! + 10").trace_lines() == ["1. 5! = 120", "2. 120 + 10 = 130"]
    assert engine.evaluate("sqrt(9+16)").trace_lines() == ["1. 9 + 16 = 25", "2. sqrt(25) = 5"]


def test_trace_is_empty_for_a_plain_number(engine):
    assert engine.evaluate("42").trace == ()


# ---- formatting ----------------------------------------------------------------------
def test_formatting_defaults():
    assert format_number(50.0) == "50"
    assert format_number(0.1 + 0.2) == "0.3"
    assert format_number(1 / 3, precision=4) == "0.3333"
    assert format_number(-2.50) == "-2.5"
    assert format_number(0.0) == "0"


def test_formatting_scientific():
    assert format_number(123456.0, 6, scientific=True) == "1.23456e+5"
    assert format_number(1.5e20) == "1.5e+20"
    assert format_number(2e-9) == "2e-9"


def test_precision_setting_is_clamped_and_applied():
    eng = CalculatorEngine(precision=3)
    assert eng.evaluate("1/3").formatted == "0.333"
    eng.precision = 99
    assert eng.precision == 15
    eng.precision = -4
    assert eng.precision == 0


def test_internal_value_keeps_full_precision():
    result = CalculatorEngine(precision=2).evaluate("1/3")
    assert result.formatted == "0.33"
    assert result.value == pytest.approx(1 / 3, abs=1e-15)


# ---- memory -----------------------------------------------------------------------------
def test_memory_operations_and_callback():
    seen = []
    mem = Memory(on_change=seen.append)
    assert not mem.has_value
    mem.add(5)
    mem.add(2.5)
    mem.subtract(1)
    assert mem.recall() == 6.5
    mem.clear()
    assert mem.recall() == 0 and not mem.has_value
    assert seen == [5.0, 7.5, 6.5, 0.0]
