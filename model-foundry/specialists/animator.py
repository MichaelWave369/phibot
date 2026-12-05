"""Bounded motion curves represented as editable sprite keyframes."""

import math

import numpy as np

from foundry import SPECIALISTS
from .domain import Domain, fields, integer, list_of, mean_absolute, real, rounded, schema

BRIEF, ARTIFACT = SPECIALISTS["animator"]
FRAMES = 7


def validate(i):
    fields(i, "schema start end duration_ms easing bend squash")
    schema(i, BRIEF)
    for name in ("start", "end"):
        for component in list_of(i[name], 2):
            real(component, 0.12, 0.88)
    if math.dist(i["start"], i["end"]) < 0.18:
        raise ValueError("sprite endpoints are too close")
    integer(i["duration_ms"], 400, 3000)
    real(i["easing"], 0, 1)
    real(i["bend"], -1, 1)
    real(i["squash"], 0, 1)
    return i


def sample(rng):
    start = [rounded(x) for x in rng.uniform(0.12, 0.88, 2)]
    end = [rounded(x) for x in rng.uniform(0.12, 0.88, 2)]
    while math.dist(start, end) < 0.18:
        end = [rounded(x) for x in rng.uniform(0.12, 0.88, 2)]
    return {
        "schema": BRIEF,
        "start": start,
        "end": end,
        "duration_ms": int(rng.integers(400, 3001)),
        "easing": rounded(rng.random()),
        "bend": rounded(rng.uniform(-1, 1)),
        "squash": rounded(rng.random()),
    }


def encode(i):
    return [
        *i["start"],
        *i["end"],
        i["duration_ms"] / 3000,
        i["easing"],
        (i["bend"] + 1) / 2,
        i["squash"],
    ]


def target(i):
    values = []
    for index in range(1, FRAMES - 1):
        t = index / (FRAMES - 1)
        ease = i["easing"]
        progress = t + ease * (t * t * (3 - 2 * t) - t)
        space = math.dist(i["start"], i["end"])
        arc = (1 + 0.9 * i["bend"] * math.sin(math.pi * t) * (0.6 + 0.34 * space)) / 2
        speed = i["squash"] * math.sin(math.pi * t) ** 2 * (0.73 + 0.18 * ease)
        values.extend((progress, arc, speed))
    return values


def decode(i, y):
    start = np.asarray(i["start"])
    delta = np.asarray(i["end"]) - start
    normal = np.asarray([-delta[1], delta[0]]) / np.linalg.norm(delta)
    frames = [{"time_ms": 0, "position": i["start"], "scale": [1, 1]}]
    for idx, (p, a, s) in enumerate(np.asarray(y).reshape(-1, 3), 1):
        position = np.clip(start + p * delta + 0.25 * (2 * a - 1) * normal, 0.035, 0.965)
        frames.append(
            {
                "time_ms": round(i["duration_ms"] * idx / (FRAMES - 1)),
                "position": [rounded(v) for v in position],
                "scale": [rounded(1 + 0.22 * s), rounded(1 - 0.22 * s)],
            }
        )
    frames.append({"time_ms": i["duration_ms"], "position": i["end"], "scale": [1, 1]})
    return {
        "schema": ARTIFACT,
        "canvas_space": "normalized-2d",
        "duration_ms": i["duration_ms"],
        "keyframes": frames,
    }


def check(i, art):
    fields(art, "schema canvas_space duration_ms keyframes")
    schema(art, ARTIFACT)
    frames = list_of(art["keyframes"], FRAMES)
    if art["canvas_space"] != "normalized-2d" or art["duration_ms"] != i["duration_ms"]:
        raise ValueError("timeline mismatch")
    expected = decode(i, target(i))["keyframes"]
    minimum = 0
    for frame in frames:
        fields(frame, "time_ms position scale")
        minimum = integer(frame["time_ms"], minimum, i["duration_ms"]) + 1
        for val in list_of(frame["position"], 2):
            real(val, 0, 1)
        for val in list_of(frame["scale"], 2):
            real(val, 0.5, 1.5)
    if frames[0] != expected[0] or frames[-1] != expected[-1]:
        raise ValueError("missing exact endpoints")
    return {
        "motion_position_mae": mean_absolute(
            [f["position"] for f in frames], [f["position"] for f in expected]
        )
    }


def export(art, ext):
    if ext != ".svg":
        raise ValueError("animator exports .svg")
    frames = art["keyframes"]
    coordinates = [f"{x * 500:.4f},{y * 300:.4f}" for x, y in (f["position"] for f in frames)]
    translations = ";".join(point.replace(",", " ") for point in coordinates)
    times = ";".join(f"{frame['time_ms'] / art['duration_ms']:.8f}" for frame in frames)
    scaling = ";".join(" ".join(map(str, frame["scale"])) for frame in frames)
    duration = art["duration_ms"]
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 300" aria-label="Motion study">\n'
        '<rect width="500" height="300" fill="#162c30"/>\n'
        f'<polyline fill="none" stroke="#7fa6a5" stroke-dasharray="4 6" points="{" ".join(coordinates)}"/>\n'
        f'<g transform="translate({coordinates[0]})">\n'
        f'<animateTransform attributeName="transform" type="translate" values="{translations}" '
        f'keyTimes="{times}" dur="{duration}ms" repeatCount="indefinite"/>\n'
        '<ellipse rx="19" ry="19" fill="#dcf098">\n'
        f'<animateTransform attributeName="transform" type="scale" values="{scaling}" '
        f'keyTimes="{times}" dur="{duration}ms" repeatCount="indefinite"/>\n'
        "</ellipse></g></svg>\n"
    ).encode()


DOMAIN = Domain(
    "animator",
    8,
    15,
    validate,
    sample,
    encode,
    target,
    decode,
    check,
    "motion_position_mae",
    export,
)
