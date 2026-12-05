"""Passive RC filter design under an ideal educational model."""

import math

from foundry import SPECIALISTS
from .domain import Domain, fields, logarithmic, real, rounded, schema

BRIEF, ARTIFACT = SPECIALISTS["engineer"]
RANGE_R = (680, 68000)
RANGE_C = (1e-9, 1e-5)
E12 = (10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82)
RS = [r * 10**d for d in range(1, 5) for r in E12 if RANGE_R[0] <= r * 10**d <= RANGE_R[1]]
CS = [
    round(c * 10.0**d, 14)
    for d in range(-10, -5)
    for c in E12
    if RANGE_C[0] <= round(c * 10.0**d, 14) <= RANGE_C[1]
]


def validate(i):
    fields(i, "schema cutoff_hz max_resistance_ohm impedance_preference")
    schema(i, BRIEF)
    real(i["cutoff_hz"], 30, 3000)
    real(i["max_resistance_ohm"], 2200, 68000)
    real(i["impedance_preference"], 0, 1)
    return i


def sample(rng):
    return {
        "schema": BRIEF,
        "cutoff_hz": rounded(30 * 100.0 ** rng.random()),
        "max_resistance_ohm": rounded(2200 * (68000 / 2200) ** rng.random()),
        "impedance_preference": rounded(rng.random()),
    }


def encode(i):
    return [
        logarithmic(i["cutoff_hz"], 30, 3000),
        logarithmic(i["max_resistance_ohm"], 2200, 68000),
        i["impedance_preference"],
    ]


def target(i):
    f, m, p = i["cutoff_hz"], i["max_resistance_ohm"], i["impedance_preference"]
    r = 680 * (m / 680) ** (0.13 + 0.71 * p**1.4)
    c = 1 / (math.tau * f * r)
    return [logarithmic(r, *RANGE_R), logarithmic(min(max(c, RANGE_C[0]), RANGE_C[1]), *RANGE_C)]


def nearest(series, value):
    return min(series, key=lambda e: abs(math.log(e / value)))


def decode(i, y):
    r = nearest([r for r in RS if r <= i["max_resistance_ohm"]], 680 * 100.0 ** y[0])
    c = nearest(CS, 1e-9 * 10000.0 ** y[1])
    return {
        "schema": ARTIFACT,
        "circuit": "rc-lowpass",
        "resistor_ohm": r,
        "capacitor_f": c,
        "wiring": [["in", "R", "out"], ["out", "C", "ground"]],
    }


def check(i, art):
    fields(art, "schema circuit resistor_ohm capacitor_f wiring")
    schema(art, ARTIFACT)
    if art["circuit"] != "rc-lowpass" or art["wiring"] != [
        ["in", "R", "out"],
        ["out", "C", "ground"],
    ]:
        raise ValueError("unsupported ideal circuit")
    r = real(art["resistor_ohm"], RANGE_R[0], i["max_resistance_ohm"])
    c = real(art["capacitor_f"], *RANGE_C)
    if r not in RS or c not in CS:
        raise ValueError("component outside E12 inventory")
    achieved = 1 / (math.tau * r * c)
    return {
        "cutoff_log_error": abs(math.log(achieved / i["cutoff_hz"])),
        "ideal_cutoff_hz": achieved,
        "within_20_percent": float(abs(achieved / i["cutoff_hz"] - 1) <= 0.20),
    }


def export(art, ext):
    if ext != ".cir":
        raise ValueError("engineer exports .cir")
    return (
        "* PhiEngineer ideal small-signal RC proposal\n"
        "Vin in 0 AC 1\n"
        f"R1 in out {art['resistor_ohm']}\n"
        f"C1 out 0 {art['capacitor_f']}\n"
        ".ac dec 40 1 100000\n.end\n"
    ).encode()


DOMAIN = Domain(
    "engineer", 3, 2, validate, sample, encode, target, decode, check, "cutoff_log_error", export
)
