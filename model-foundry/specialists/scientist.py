"""Allocate a bounded sampling plan for a synthetic damped signal."""

import math

from foundry import SPECIALISTS
from .domain import Domain, fields, integer, logarithmic, mean_absolute, real, rounded, schema

BRIEF, ARTIFACT = SPECIALISTS["scientist"]


def validate(i):
    fields(i, "schema frequency_hz decay_seconds noise_sd minimum_effect max_points")
    schema(i, BRIEF)
    for key, lo, hi in (
        ("frequency_hz", 1, 40),
        ("decay_seconds", 0.3, 6),
        ("noise_sd", 0.02, 1),
        ("minimum_effect", 0.05, 1),
    ):
        real(i[key], lo, hi)
    integer(i["max_points"], 800, 6000)
    return i


def sample(rng):
    return {
        "schema": BRIEF,
        "max_points": int(rng.integers(800, 6001)),
        "frequency_hz": rounded(40.0 ** rng.random()),
        "decay_seconds": rounded(0.3 * 20.0 ** rng.random()),
        "noise_sd": rounded(0.02 * 50.0 ** rng.random()),
        "minimum_effect": rounded(0.05 * 20.0 ** rng.random()),
    }


def encode(i):
    return [
        logarithmic(i["frequency_hz"], 1, 40),
        logarithmic(i["decay_seconds"], 0.3, 6),
        logarithmic(i["noise_sd"], 0.02, 1),
        logarithmic(i["minimum_effect"], 0.05, 1),
        logarithmic(i["max_points"], 800, 6000),
    ]


def target(i):
    snr = i["noise_sd"] / i["minimum_effect"]
    stress = snr / (1 + snr)
    f = i["frequency_hz"]
    duration = i["decay_seconds"]
    factor = math.sqrt(i["max_points"] / 6000)
    rate = max(4, f * (3.1 + 3.3 * stress))
    window = min(12.0, max(0.5, duration * (1.55 + 0.7 * factor) + 0.16 * stress))
    reps = min(12.0, 2 + 9 * stress**1.7)
    return [logarithmic(rate, 4, 280), logarithmic(window, 0.5, 12), (reps - 2) / 10]


def decode(i, y):
    rate = round(4 * 70.0 ** y[0])
    window = 0.5 * 24.0 ** y[1]
    replicates = 2 + round(y[2] * 10)
    # Preserve the repetition choice and enforce the declared point budget.
    observations = min(max(4, round(rate * window)), i["max_points"] // replicates)
    return {
        "schema": ARTIFACT,
        "system": "synthetic-damped-signal",
        "sample_rate_hz": rate,
        "observations_per_trial": observations,
        "trials": replicates,
        "points_total": replicates * observations,
        "observable": "normalized-amplitude",
    }


def check(i, art):
    fields(
        art, "schema system sample_rate_hz observations_per_trial trials points_total observable"
    )
    schema(art, ARTIFACT)
    if (art["system"], art["observable"]) != ("synthetic-damped-signal", "normalized-amplitude"):
        raise ValueError("unsupported study domain")
    rate = integer(art["sample_rate_hz"], 4, 280)
    reps = integer(art["trials"], 2, 12)
    observations = integer(art["observations_per_trial"], 4, i["max_points"] // reps)
    if integer(art["points_total"], 8, i["max_points"]) != observations * reps:
        raise ValueError("inconsistent sample budget")
    expected = decode(i, target(i))
    stat = [rate / 280, observations / i["max_points"], reps / 12]
    want = [
        expected["sample_rate_hz"] / 280,
        expected["observations_per_trial"] / i["max_points"],
        expected["trials"] / 12,
    ]
    return {
        "sampling_policy_mae": mean_absolute(stat, want),
        "sample_rate_at_least_twice_frequency": float(rate >= 2 * i["frequency_hz"]),
        "window_at_least_decay_time": float(observations / rate >= i["decay_seconds"]),
    }


DOMAIN = Domain(
    "scientist", 5, 3, validate, sample, encode, target, decode, check, "sampling_policy_mae"
)
