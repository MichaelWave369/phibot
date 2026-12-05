"""Original procedural teacher and disjoint seeded family generator."""
import math
from dataclasses import dataclass

import numpy as np

from foundry import canonical, digest

# Each row declares semantic roles. Anchors establish topology; the network
# predicts position, size, palette and typography within those broad slots.
OBJECTIVES = {
    "poster": (("label",), ("title",), ("art",), ("body", "action")),
    "geometric": (("art", "art"), ("art",), ("art", "art")),
    "interface": (("label", "action"), ("title",), ("body", "art"), ("action",)),
    "dashboard": (("title", "metric"), ("metric", "metric"), ("art", "body"), ("label",)),
    "brand": (("art", "title"), ("label", "body"), ("art",)),
    "invitation": (("label",), ("title",), ("art",), ("body",), ("action",)),
    "editorial": (("label", "label"), ("title",), ("art", "body"), ("body", "body")),
    "responsive": (("title", "art"), ("body", "body", "body"), ("action",)),
    "slide": (("label",), ("title",), ("body", "art"), ("label", "metric")),
}
ROLES = ("label", "title", "art", "body", "action", "metric")
TEXT = {
    "label": "FIELD NOTES / 01", "title": "FORM IN MOTION",
    "body": "Ideas take shape in the space between.", "action": "EXPLORE THE STUDY",
    "metric": "03 / 09",
}
BRIEF = "phidesign.brief.v1"
GENERATOR = "first-canvas.procedural.v1"
PARTITIONS = {"train": 11, "validation": 23, "test": 37}
FEATURES = len(OBJECTIVES) + len(ROLES) + 17
DESIGN_OUTPUTS = 14


@dataclass(frozen=True)
class Slot:
    role: str
    x: float
    y: float
    w: float
    h: float
    row: int
    col: int
    count: int


def bounded(value, low, high):
    return (type(value) in (int, float) and low <= value <= high)


def brief(value):
    keys = {"schema", "objective", "width", "height", "margin", "gap", "contrast",
            "hue", "warmth", "balance", "seed"}
    if type(value) is not dict or set(value) != keys or value["schema"] != BRIEF:
        raise ValueError("expected exact phidesign.brief.v1 fields")
    if type(value["objective"]) is not str or value["objective"] not in OBJECTIVES:
        raise ValueError("unknown objective")
    for key, low, high in (("width", 240, 2400), ("height", 240, 2400),
                           ("seed", 0, 2**31 - 1)):
        if type(value[key]) is not int or not low <= value[key] <= high:
            raise ValueError(f"invalid {key}")
    if not 0.4 <= value["width"] / value["height"] <= 2.5:
        raise ValueError("aspect ratio must be within 0.4–2.5")
    for key, low, high in (("margin", .025, .16), ("gap", .008, .04),
                           ("contrast", 4.5, 7), ("hue", 0, 1),
                           ("warmth", 0, 1), ("balance", 0, 1)):
        if not bounded(value[key], low, high):
            raise ValueError(f"invalid {key}")
    return value


def slots(intent):
    rows = OBJECTIVES[intent["objective"]]
    if intent["objective"] == "responsive" and intent["width"] < intent["height"]:
        rows = tuple((role,) for row in rows for role in row)
    m, gap = intent["margin"], intent["gap"]
    weights = [max({"title": 1.15, "art": 1.65, "body": 1., "metric": .95,
                    "label": .55, "action": .62}[role] for role in row) for row in rows]
    usable = 1 - 2 * m - gap * (len(rows) - 1)
    y = m
    result = []
    for i, row in enumerate(rows):
        h = usable * weights[i] / sum(weights)
        w = (1 - 2 * m - gap * (len(row) - 1)) / len(row)
        for j, role in enumerate(row):
            result.append(Slot(role, m + j * (w + gap), y, w, h, i, j, len(row)))
        y += h + gap
    return result


def signals(intent):
    angle = math.tau * intent["hue"]
    phase = math.tau * ((intent["seed"] * 2654435761 % 2**32) / 2**32)
    return math.cos(angle), math.sin(angle), math.cos(phase), math.sin(phase)


def features(intent, layout):
    ca, sa, cp, sp = signals(intent)
    return np.asarray([
        [float(intent["objective"] == key) for key in OBJECTIVES]
        + [float(slot.role == role) for role in ROLES]
        + [slot.x, slot.y, slot.w, slot.h, slot.row / 5, slot.col / 2, slot.count / 3,
           math.log(intent["width"] / intent["height"]), intent["margin"] * 5,
           intent["gap"] * 20, (intent["contrast"] - 4.5) / 2.5,
           intent["warmth"], intent["balance"], ca, sa, cp, sp]
        for slot in layout
    ], dtype=np.float32)


def teacher(intent, layout):
    ca, sa, cp, sp = signals(intent)
    warm, balance = intent["warmth"], intent["balance"]
    palette = np.asarray([ca, -.5 * ca + .866 * sa, -.5 * ca - .866 * sa])
    light = .12 + .76 * warm
    background = light + .09 * palette
    ink = .045 + .90 / (1 + math.exp(18 * (warm - .51))) - .025 * palette
    rows = []
    for slot in layout:
        role = ROLES.index(slot.role)
        wave = math.sin(.83 * slot.row + .9 * role + 1.2 * sp)
        width = .72 + .17 * balance + .065 * wave
        height = .76 + .09 * cp + .08 * math.cos(role + slot.row)
        left = (1 - width) * (.5 + .42 * (1 - balance) * sp)
        top = (1 - height) * (.45 + .32 * wave)
        fill = .50 + .34 * np.roll(palette, (role + slot.col) % 3) + .09 * cp
        font = (.82 if slot.role == "title" else .64 if slot.role == "metric" else .45)
        font += .07 * sp - .06 * (slot.count - 1)
        rows.append([left, top, width, height, *background, *ink, *fill, font])
    return np.clip(rows, .005, .995).astype(np.float32)


def family_brief(seed, split, family, sibling):
    # Families never cross partitions. Siblings share the latent style,
    # orientation and brief constraints and vary seed and dimensions.
    rng = np.random.default_rng(np.random.SeedSequence([seed, PARTITIONS[split], family]))
    objective = tuple(OBJECTIVES)[family % len(OBJECTIVES)]
    aspect = float(rng.uniform(.53, 2.20))
    height = round(rng.uniform(380, 980))
    value = {"schema": BRIEF, "objective": objective, "width": round(height * aspect),
             "height": height, "margin": float(rng.uniform(.035, .14)),
             "gap": float(rng.uniform(.009, .033)), "contrast": float(rng.uniform(4.5, 7)),
             "hue": float(rng.random()), "warmth": float(rng.random()),
             "balance": float(rng.random()), "seed": int(rng.integers(0, 2**30))}
    value["width"] = max(240, value["width"] + (13 if sibling else 0))
    value["height"] += 17 if sibling else 0
    value["seed"] += sibling
    return brief(value)


def partition(seed, split, families):
    return [(f"{split}:{family:05d}", family_brief(seed, split, family, sibling))
            for family in range(families) for sibling in range(2)]


def provenance(seed, partitions):
    return {
        "schema": "phidesign.dataset.v1", "generator": GENERATOR,
        "seed": seed, "origin": "Original procedural code under repository MIT license",
        "family_seeds": PARTITIONS, "siblings_per_family": 2,
        "partitions": {name: {"families": len(rows) // 2, "briefs": len(rows),
                              "brief_sha256": digest(canonical(rows))}
                       for name, rows in partitions.items()},
    }
