"""Room allocation for an abstract three-room studio."""

import numpy as np

from foundry import SPECIALISTS
from .domain import Domain, choice, fields, list_of, mean_absolute, real, rounded, schema

BRIEF, ARTIFACT = SPECIALISTS["architect"]
ROOMS = ("commons", "studio", "quiet")


def validate(intent):
    fields(intent, "schema width_m depth_m demand daylight entry")
    schema(intent, BRIEF)
    real(intent["width_m"], 8, 24)
    real(intent["depth_m"], 7, 18)
    real(intent["daylight"], 0, 1)
    choice(intent["entry"], {"west", "east"})
    for value in list_of(intent["demand"], 3):
        real(value, 1, 8)
    return intent


def sample(rng):
    return {
        "schema": BRIEF,
        "width_m": rounded(rng.uniform(8, 24)),
        "depth_m": rounded(rng.uniform(7, 18)),
        "daylight": rounded(rng.random()),
        "entry": "west" if rng.random() < 0.5 else "east",
        "demand": [rounded(x) for x in rng.uniform(1, 8, size=3)],
    }


def encode(i):
    w, d = i["width_m"], i["depth_m"]
    return [
        w / 24,
        d / 18,
        w / d / 4,
        i["daylight"],
        float(i["entry"] == "east"),
        *[x / 8 for x in i["demand"]],
    ]


def target(i):
    a, b, c = i["demand"]
    daylight = i["daylight"]
    score = np.array(
        [
            a * (0.8 + 0.7 * daylight**2),
            b * (1.15 - 0.32 * daylight),
            c * (0.9 + 0.25 * (1 - daylight) ** 2),
        ]
    )
    return [*list(score / score.sum()), 0.32 + 0.44 * (a + b) / 16 + 0.13 * daylight]


def decode(i, output):
    w, d = i["width_m"], i["depth_m"]
    hall_w = rounded(1.1 + output[3] * 1.3)
    left = 0 if i["entry"] == "west" else hall_w
    hall = {"id": "circulation", "box_m": [rounded(w - hall_w) if left else 0, 0, hall_w, d]}
    left = 0 if left else hall_w
    scores = np.maximum(output[:3], 0.01)
    shares = 0.13 + 0.61 * scores / scores.sum()
    boundaries = [0, *[rounded(share * d) for share in np.cumsum(shares)[:2]], d]
    rooms = [
        {"id": id, "box_m": [left, lo, rounded(w - hall_w), rounded(hi - lo)]}
        for id, lo, hi in zip(ROOMS, boundaries, boundaries[1:])
    ]
    entry = [0 if i["entry"] == "west" else w, rounded(d / 2)]
    return {
        "schema": ARTIFACT,
        "footprint_m": [w, d],
        "rooms": [hall, *rooms],
        "entrance_m": entry,
        "access": [["circulation", room] for room in ROOMS],
    }


def check(i, art):
    fields(art, "schema footprint_m rooms entrance_m access")
    schema(art, ARTIFACT)
    w, d = i["width_m"], i["depth_m"]
    if art["footprint_m"] != [w, d]:
        raise ValueError("footprint mismatch")
    boxes = []
    for expected, item in zip(("circulation", *ROOMS), list_of(art["rooms"], 4)):
        fields(item, "id box_m")
        if item["id"] != expected:
            raise ValueError("unexpected room")
        x, y, bw, bh = list_of(item["box_m"], 4)
        boxes.append((real(x, 0, w), real(y, 0, d), real(bw, 0.5, w), real(bh, 0.5, d)))
        if x + bw > w + 1e-5 or y + bh > d + 1e-5:
            raise ValueError("room outside footprint")
    cx, cy, cw, ch = boxes[0]
    entrance_x = 0 if i["entry"] == "west" else w
    if (
        art["entrance_m"] != [entrance_x, rounded(d / 2)]
        or art["access"] != [["circulation", room] for room in ROOMS]
        or not (cx - 1e-5 <= entrance_x <= cx + cw + 1e-5)
        or cy != 0
        or ch != d
        or cw < 1.1
    ):
        raise ValueError("invalid circulation")
    edge = 0.0
    for x, y, bw, bh in boxes[1:]:
        if (
            abs(y - edge) > 1e-5
            or abs(w - bw - cw) > 1e-5
            or abs(
                (x if i["entry"] == "west" else x + bw) - (cx + cw if i["entry"] == "west" else cx)
            )
            > 1e-5
        ):
            raise ValueError("broken adjacency or overlap")
        edge += bh
    if abs(edge - d) > 1e-5:
        raise ValueError("rooms do not cover the depth")
    expected = 0.13 + 0.61 * np.asarray(target(i)[:3])
    return {"room_share_mae": mean_absolute([x[3] / d for x in boxes[1:]], expected)}


def export(art, ext):
    if ext != ".svg":
        raise ValueError("architect exports .svg")
    strokes = ["#315454", "#395272", "#716648", "#704a56"]
    w, d = art["footprint_m"]
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-.25 -.25 {w + 0.5} {d + 0.5}">']
    for item, color in zip(art["rooms"], strokes):
        x, y, bw, bh = item["box_m"]
        svg.append(
            f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" fill="{color}" '
            f'stroke="#fff" stroke-width=".06"/>'
        )
        size = ".22" if item["id"] == "circulation" else ".32"
        svg.append(
            f'<text x="{x + bw / 2}" y="{y + bh / 2}" font-size="{size}" text-anchor="middle" '
            f'fill="white" font-family="sans-serif">{item["id"]}</text>'
        )
    x, y = art["entrance_m"]
    svg.append(f'<circle cx="{x}" cy="{y}" r=".14" fill="#ffc759"/></svg>')
    return ("\n".join(svg) + "\n").encode()


DOMAIN = Domain(
    "architect", 8, 4, validate, sample, encode, target, decode, check, "room_share_mae", export
)
