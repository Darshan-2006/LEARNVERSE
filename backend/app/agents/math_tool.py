"""Deterministic symbolic mathematics tool powered by SymPy (no exec/eval)."""

from __future__ import annotations

import re
from dataclasses import dataclass

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

_TRANSFORMS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

_SAFE_LOCALS = {
    "x": sp.Symbol("x"),
    "y": sp.Symbol("y"),
    "z": sp.Symbol("z"),
    "t": sp.Symbol("t"),
    "n": sp.Symbol("n"),
    "pi": sp.pi,
    "e": sp.E,
    "E": sp.E,
    "oo": sp.oo,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "exp": sp.exp,
    "log": sp.log,
    "ln": sp.log,
    "sqrt": sp.sqrt,
    "Abs": sp.Abs,
}


@dataclass(slots=True)
class MathToolResult:
    detected: bool
    operation: str
    expression: str
    result_text: str
    result_latex: str

    def to_prompt_block(self) -> str:
        return (
            f"Operation: {self.operation}\n"
            f"Parsed expression: {self.expression}\n"
            f"Verified result: {self.result_text}\n"
            f"LaTeX: $${self.result_latex}$$"
        )


def _clean_expr_string(raw: str) -> str:
    cleaned = raw.strip().strip("$`").rstrip("?.!,;")
    cleaned = cleaned.replace("−", "-").replace("×", "*").replace("÷", "/")
    return cleaned


def run_symbolic_math(user_query: str) -> MathToolResult | None:
    """Detect and deterministically evaluate safe symbolic math expressions via SymPy."""
    text = user_query.strip()
    if not text or len(text) > 500:
        return None

    lower = text.lower()
    x = _SAFE_LOCALS["x"]

    # 1. Derivative: "derivative of x^3 + 2x" or "differentiate sin(x)*x"
    deriv_match = re.search(
        r"(?:derivative of|differentiate|d/dx)\s+([a-zA-Z0-9_+\-*/^().\s]+)",
        text,
        re.IGNORECASE,
    )
    if deriv_match:
        expr_str = _clean_expr_string(deriv_match.group(1))
        try:
            expr = parse_expr(expr_str, local_dict=_SAFE_LOCALS, transformations=_TRANSFORMS)
            res = sp.diff(expr, x)
            return MathToolResult(
                detected=True,
                operation="differentiate(x)",
                expression=str(expr),
                result_text=str(res),
                result_latex=sp.latex(res),
            )
        except Exception:
            pass

    # 2. Integral: "integrate x^2 + 3*x"
    int_match = re.search(
        r"(?:integral of|integrate)\s+([a-zA-Z0-9_+\-*/^().\s]+)",
        text,
        re.IGNORECASE,
    )
    if int_match:
        expr_str = _clean_expr_string(int_match.group(1))
        try:
            expr = parse_expr(expr_str, local_dict=_SAFE_LOCALS, transformations=_TRANSFORMS)
            res = sp.integrate(expr, x)
            return MathToolResult(
                detected=True,
                operation="integrate(x)",
                expression=str(expr),
                result_text=f"{res} + C",
                result_latex=f"{sp.latex(res)} + C",
            )
        except Exception:
            pass

    # 3. Equation solving: "solve x^2 - 5x + 6 = 0" or "x^2 - 4 = 0"
    eq_match = re.search(
        r"(?:solve\s+)?([a-zA-Z0-9_+\-*/^().\s]+=[a-zA-Z0-9_+\-*/^().\s]+)",
        text,
        re.IGNORECASE,
    )
    if eq_match and ("solve" in lower or "x" in eq_match.group(1) or "y" in eq_match.group(1)):
        raw_eq = eq_match.group(1)
        parts = raw_eq.split("=", 1)
        if len(parts) == 2:
            try:
                lhs = parse_expr(
                    _clean_expr_string(parts[0]),
                    local_dict=_SAFE_LOCALS,
                    transformations=_TRANSFORMS,
                )
                rhs = parse_expr(
                    _clean_expr_string(parts[1]),
                    local_dict=_SAFE_LOCALS,
                    transformations=_TRANSFORMS,
                )
                syms = sorted(list((lhs - rhs).free_symbols), key=lambda s: s.name)
                if syms:
                    sol = sp.solve(sp.Eq(lhs, rhs), syms[0])
                    return MathToolResult(
                        detected=True,
                        operation=f"solve({syms[0].name})",
                        expression=f"{lhs} = {rhs}",
                        result_text=str(sol),
                        result_latex=sp.latex(sol),
                    )
            except Exception:
                pass

    # 4. Arithmetic / algebraic simplification: "calculate 2^10 + 15*3" or "simplify (x^2-1)/(x-1)"
    calc_match = re.search(
        r"(?:calculate|compute|evaluate|simplify|factor|expand)\s+([a-zA-Z0-9_+\-*/^().\s]+)",
        text,
        re.IGNORECASE,
    )
    if calc_match:
        expr_str = _clean_expr_string(calc_match.group(1))
        try:
            expr = parse_expr(expr_str, local_dict=_SAFE_LOCALS, transformations=_TRANSFORMS)
            if "factor" in lower:
                res = sp.factor(expr)
                op_name = "factor"
            elif "expand" in lower:
                res = sp.expand(expr)
                op_name = "expand"
            else:
                res = sp.simplify(expr)
                op_name = "simplify"
            return MathToolResult(
                detected=True,
                operation=op_name,
                expression=str(expr),
                result_text=str(res),
                result_latex=sp.latex(res),
            )
        except Exception:
            pass

    return None
