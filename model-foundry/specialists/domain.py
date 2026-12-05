"""Input contracts and numerical helpers for the independent domain modules."""

from dataclasses import dataclass
from collections.abc import Callable
import math

import numpy as np

from foundry import SPECIALISTS


@dataclass(frozen=True)
class Domain:
    name: str
    input_size: int
    output_size: int
    validate: Callable
    sample: Callable
    encode: Callable
    target: Callable
    decode: Callable
    check: Callable
    metric: str
    export: Callable | None = None

    @property
    def schema(self):
        return SPECIALISTS[self.name][0]

    @property
    def artifact_schema(self):
        return SPECIALISTS[self.name][1]


def fields(value, expected):
    if type(value) is not dict or set(value) != set(expected.split()):
        raise ValueError(f"expected exact fields: {expected}")


def real(value, low, high):
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f"expected number in [{low}, {high}]")
    return float(value)


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"expected integer in [{low}, {high}]")
    return value


def list_of(value, length):
    if type(value) is not list or len(value) != length:
        raise ValueError(f"expected a list of length {length}")
    return value


def choice(value, options):
    if type(value) is not str or value not in options:
        raise ValueError("invalid option")
    return value


def schema(value, expected):
    if value["schema"] != expected:
        raise ValueError("unsupported schema")


def normalized(value, low, high):
    return (value - low) / (high - low)


def logarithmic(value, low, high):
    return math.log(value / low) / math.log(high / low)


def rounded(value, digits=6):
    return round(float(value), digits)


def mean_absolute(first, second):
    return float(np.mean(np.abs(np.asarray(first, dtype=float) - np.asarray(second, dtype=float))))
