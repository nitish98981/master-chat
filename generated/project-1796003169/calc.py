"""
calc.py – Core calculator logic.

Provides four basic operations:
    add(a, b), sub(a, b), mul(a, b), div(a, b)

All functions accept numbers (int or float) and return the result.
"""
from __future__ import annotations
from typing import Union

Number = Union[int, float]


def add(a: Number, b: Number) -> Number:
    """Return a + b."""
    return a + b


def sub(a: Number, b: Number) -> Number:
    """Return a - b."""
    return a - b


def mul(a: Number, b: Number) -> Number:
    """Return a * b."""
    return a * b


def div(a: Number, b: Number) -> Number:
    """Return a / b. Raises ZeroDivisionError if b is 0."""
    if b == 0:
        raise ZeroDivisionError("division by zero")
    return a / b
