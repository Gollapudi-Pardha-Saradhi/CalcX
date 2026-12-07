"""Turns user text into a *validated* Python AST. Nothing is executed here.

Pipeline:
    text --tokenize--> tokens --transform--> normalized source --ast.parse-->
    tree --validate (whitelist)--> safe tree

Transform step handles calculator conveniences Python does not have:
    5!        -> factorial(5)
    50%       -> (50/100)
    2pi, 3(4) -> 2*pi, 3*(4)     (implicit multiplication)
    x^2       -> x**2
    sqrt symbol, times/divide signs, unicode minus, pi symbol
"""

from __future__ import annotations

import ast
import re
from typing import NamedTuple

from .errors import (
    EmptyExpressionError,
    ExpressionSyntaxError,
    ExpressionTooComplexError,
    UnsafeExpressionError,
)
from .scientific import CONSTANTS, FUNCTION_NAMES

# ---- complexity limits (protect against hostile / accidental huge input) ----
MAX_EXPRESSION_LENGTH = 200
MAX_NODES = 120
MAX_DEPTH = 30
MAX_NUMBER_LENGTH = 30

_TOKEN_RE = re.compile(
    r"""
    (?P<NUM>(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)
  | (?P<PI>\u03c0)
  | (?P<NAME>[A-Za-z_][A-Za-z_0-9]*)
  | (?P<OP>\*\*|[+\-*/%!^\u00d7\u00f7\u2212\u221a])
  | (?P<LPAR>\()
  | (?P<RPAR>\))
  | (?P<COMMA>,)
    """,
    re.VERBOSE,
)

_OP_ALIASES = {"\u00d7": "*", "\u00f7": "/", "\u2212": "-", "^": "**"}


class Token(NamedTuple):
    kind: str
    text: str


def _tokenize(text: str) -> list[Token]:
    tokens: list[Token] = []
    pos = 0
    while pos < len(text):
        if text[pos].isspace():
            pos += 1
            continue
        match = _TOKEN_RE.match(text, pos)
        if match is None:
            raise ExpressionSyntaxError(f"Unexpected character '{text[pos]}'")
        kind = match.lastgroup
        value = match.group()
        pos = match.end()

        if kind == "NUM":
            if len(value) > MAX_NUMBER_LENGTH:
                raise ExpressionTooComplexError("A number in the expression is too long")
            if value.isdigit():
                value = str(int(value))  # Python rejects '007'
            tokens.append(Token("NUM", value))
        elif kind == "PI":
            tokens.append(Token("NAME", "pi"))
        elif kind == "NAME":
            tokens.append(Token("NAME", value.lower()))
        elif kind == "OP":
            tokens.append(Token("OP", _OP_ALIASES.get(value, value)))
        else:
            tokens.append(Token(kind, value))
    return tokens


def _is_constant(token: Token) -> bool:
    return token.kind == "NAME" and token.text in CONSTANTS


def _ends_value(token: Token) -> bool:
    return token.kind in ("NUM", "RPAR") or _is_constant(token)


def _starts_value(token: Token) -> bool:
    return token.kind in ("NUM", "NAME", "LPAR")


def _implicit_multiply(out: list[Token], nxt: Token) -> None:
    """Insert '*' where the user omitted it: 2pi, 3(4), (1+2)(3+4)."""
    if not out:
        return
    prev = out[-1]
    if _ends_value(prev) and _starts_value(nxt):
        if prev.kind == "NUM" and nxt.kind == "NUM":
            raise ExpressionSyntaxError("Invalid number format")
        out.append(Token("OP", "*"))


def _pop_operand(out: list[Token]) -> list[Token]:
    """Remove and return the operand that a postfix operator applies to."""
    last = out.pop()
    if last.kind != "RPAR":
        return [last]

    collected = [last]
    depth = 1
    while out and depth > 0:
        tok = out.pop()
        collected.append(tok)
        if tok.kind == "RPAR":
            depth += 1
        elif tok.kind == "LPAR":
            depth -= 1
    if depth != 0:
        raise ExpressionSyntaxError("Unbalanced parentheses")
    # sin(30)! -> keep the function name with its parentheses
    if out and out[-1].kind == "NAME" and out[-1].text not in CONSTANTS:
        collected.append(out.pop())
    collected.reverse()
    return collected


def _transform(tokens: list[Token]) -> list[Token]:
    out: list[Token] = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]

        # Postfix operators: ! and %
        if tok.kind == "OP" and tok.text in ("!", "%"):
            if not out or not _ends_value(out[-1]):
                raise ExpressionSyntaxError(f"'{tok.text}' must follow a number or ')'")
            operand = _pop_operand(out)
            if tok.text == "!":
                out.extend([Token("NAME", "factorial"), Token("LPAR", "("), *operand,
                            Token("RPAR", ")")])
            else:
                out.extend([Token("LPAR", "("), *operand, Token("OP", "/"),
                            Token("NUM", "100"), Token("RPAR", ")")])
            i += 1
            continue

        # Prefix square-root sign: sqrt 144  ->  sqrt(144)
        if tok.kind == "OP" and tok.text == "\u221a":
            sqrt_tok = Token("NAME", "sqrt")
            _implicit_multiply(out, sqrt_tok)
            out.append(sqrt_tok)
            nxt = tokens[i + 1] if i + 1 < len(tokens) else None
            if nxt is None:
                raise ExpressionSyntaxError("Expected a number after the square-root sign")
            if nxt.kind == "LPAR":
                i += 1
            elif nxt.kind in ("NUM", "NAME"):
                out.extend([Token("LPAR", "("), nxt, Token("RPAR", ")")])
                i += 2
            else:
                raise ExpressionSyntaxError("Expected a number after the square-root sign")
            continue

        _implicit_multiply(out, tok)
        out.append(tok)
        i += 1
    return out


# ---------------------------------------------------------------------------
# Whitelist validation
# ---------------------------------------------------------------------------
_ALLOWED_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)
_ALLOWED_UNARY = (ast.UAdd, ast.USub)


def _validate(node: ast.AST, depth: int, counter: list[int]) -> None:
    counter[0] += 1
    if counter[0] > MAX_NODES:
        raise ExpressionTooComplexError("The expression is too complex")
    if depth > MAX_DEPTH:
        raise ExpressionTooComplexError("The expression is nested too deeply")

    if isinstance(node, ast.Expression):
        _validate(node.body, depth + 1, counter)
    elif isinstance(node, ast.BinOp):
        if not isinstance(node.op, _ALLOWED_BINOPS):
            raise UnsafeExpressionError(f"Operator '{type(node.op).__name__}' is not supported")
        _validate(node.left, depth + 1, counter)
        _validate(node.right, depth + 1, counter)
    elif isinstance(node, ast.UnaryOp):
        if not isinstance(node.op, _ALLOWED_UNARY):
            raise UnsafeExpressionError(f"Operator '{type(node.op).__name__}' is not supported")
        _validate(node.operand, depth + 1, counter)
    elif isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in FUNCTION_NAMES:
            name = node.func.id if isinstance(node.func, ast.Name) else "?"
            raise UnsafeExpressionError(f"Unknown function '{name}'")
        if node.keywords:
            raise UnsafeExpressionError("Keyword arguments are not supported")
        for arg in node.args:
            if isinstance(arg, ast.Starred):
                raise UnsafeExpressionError("Unsupported syntax in function call")
            _validate(arg, depth + 1, counter)
    elif isinstance(node, ast.Name):
        if node.id in FUNCTION_NAMES:
            raise ExpressionSyntaxError(
                f"'{node.id}' needs an argument, for example {node.id}(30)"
            )
        if node.id not in CONSTANTS:
            raise UnsafeExpressionError(f"Unknown symbol '{node.id}'")
    elif isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise UnsafeExpressionError("Only numbers are allowed")
    else:
        raise UnsafeExpressionError(f"Unsupported syntax ({type(node).__name__})")


def normalize_expression(expression: str) -> str:
    """Return the Python-syntax string the engine will parse."""
    if expression is None or not expression.strip():
        raise EmptyExpressionError("Please enter an expression")
    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise ExpressionTooComplexError(
            f"Expression is too long (maximum {MAX_EXPRESSION_LENGTH} characters)"
        )
    tokens = _transform(_tokenize(expression))
    return " ".join(tok.text for tok in tokens)


def parse_expression(expression: str) -> ast.Expression:
    """Parse and validate. Returns an AST that is safe to evaluate."""
    source = normalize_expression(expression)
    try:
        tree = ast.parse(source, mode="eval")
    except SyntaxError as exc:
        raise ExpressionSyntaxError(
            "Invalid expression - check your operators and parentheses"
        ) from exc
    except (RecursionError, MemoryError) as exc:
        raise ExpressionTooComplexError("The expression is too complex") from exc

    try:
        _validate(tree, 0, [0])
    except RecursionError as exc:
        raise ExpressionTooComplexError("The expression is too complex") from exc
    return tree
