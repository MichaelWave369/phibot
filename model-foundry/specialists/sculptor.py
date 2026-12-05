"""Lathed, watertight OBJ-compatible meshes from learned radial profiles."""

from collections import defaultdict
import math

from foundry import SPECIALISTS
from .domain import Domain, fields, integer, list_of, mean_absolute, real, rounded, schema

BRIEF, ARTIFACT = SPECIALISTS["sculptor"]
RINGS, SIDES = 8, 16


def validate(i):
    fields(i, "schema height radius belly taper fluting")
    schema(i, BRIEF)
    real(i["height"], 0.5, 4)
    real(i["radius"], 0.15, 1.5)
    real(i["belly"], 0, 1)
    real(i["taper"], -1, 1)
    real(i["fluting"], 0, 1)
    return i


def sample(rng):
    return {
        "schema": BRIEF,
        "height": rounded(rng.uniform(0.5, 4)),
        "radius": rounded(rng.uniform(0.15, 1.5)),
        "belly": rounded(rng.random()),
        "taper": rounded(rng.uniform(-1, 1)),
        "fluting": rounded(rng.random()),
    }


def encode(i):
    return [i["height"] / 4, i["radius"] / 1.5, i["belly"], (1 + i["taper"]) / 2, i["fluting"]]


def target(i):
    b, t, f = i["belly"], i["taper"], i["fluting"]
    coefficients = []
    for n in range(RINGS):
        u = n / (RINGS - 1)
        coefficients.append(
            0.42 + 0.29 * b * math.sin(math.pi * u) ** (0.8 + f * 0.6) + 0.23 * t * (u - 0.5)
        )
    return coefficients


def decode(i, y):
    points = []
    for ring, c in enumerate(y):
        u = ring / (RINGS - 1)
        radius = i["radius"] * (0.38 + 1.2 * c)
        for segment in range(SIDES):
            theta = math.tau * segment / SIDES
            shell = radius * (1 + 0.075 * i["fluting"] * math.cos(4 * theta + math.tau * u))
            points.append(
                [
                    rounded(shell * math.cos(theta)),
                    rounded(u * i["height"]),
                    rounded(shell * math.sin(theta)),
                ]
            )
    bottom, top = len(points), len(points) + 1
    points.extend([[0, 0, 0], [0, i["height"], 0]])
    faces = []
    for ring in range(RINGS - 1):
        start = ring * SIDES
        for j in range(SIDES):
            a, b = start + j, start + (j + 1) % SIDES
            faces.extend([[a, a + SIDES, b + SIDES], [a, b + SIDES, b]])
    last = (RINGS - 1) * SIDES
    for j in range(SIDES):
        k = (j + 1) % SIDES
        faces.extend([[bottom, j, k], [top, last + k, last + j]])
    return {
        "schema": ARTIFACT,
        "units": "arbitrary",
        "axis": "y",
        "vertices": points,
        "triangles": faces,
    }


def check(i, art):
    fields(art, "schema units axis vertices triangles")
    schema(art, ARTIFACT)
    if (art["units"], art["axis"]) != ("arbitrary", "y"):
        raise ValueError("unsupported coordinates")
    n = RINGS * SIDES + 2
    vertices = list_of(art["vertices"], n)
    for x, y, z in [list_of(row, 3) for row in vertices]:
        real(x, -3, 3)
        # Rounding may round a caller-supplied height upwards by < 1e-6.
        real(y, 0, i["height"] + 1e-6)
        real(z, -3, 3)
    for index, v in enumerate(vertices[: n - 2]):
        if (
            abs(v[1] - i["height"] * (index // SIDES) / (RINGS - 1)) > 1e-5
            or math.hypot(v[0], v[2]) < 0.02
        ):
            raise ValueError("degenerate ring geometry")
    if vertices[-2:] != [[0, 0, 0], [0, i["height"], 0]]:
        raise ValueError("invalid cap centers")
    edges = defaultdict(list)
    used = set()
    for triangle in list_of(art["triangles"], 2 * RINGS * SIDES):
        a, b, c = [integer(index, 0, n - 1) for index in list_of(triangle, 3)]
        key = tuple(sorted((a, b, c)))
        if len(set(key)) != 3 or key in used:
            raise ValueError("degenerate or duplicate face")
        used.add(key)
        for x, y in ((a, b), (b, c), (c, a)):
            edges[(min(x, y), max(x, y))].append(x < y)
    if any(sorted(directions) != [False, True] for directions in edges.values()):
        raise ValueError("mesh edges are not closed and consistently oriented")
    if {j for edge in edges for j in edge} != set(range(n)) or n - len(edges) + len(used) != 2:
        raise ValueError("mesh topology mismatch")
    actual = [
        math.hypot(vertices[j][0], vertices[j][2]) / i["radius"] for j in range(0, n - 2, SIDES)
    ]
    expected = [
        math.hypot(v[0], v[2]) / i["radius"] for v in decode(i, target(i))["vertices"][:-2:SIDES]
    ]
    return {"radius_normalized_mae": mean_absolute(actual, expected)}


def export(art, ext):
    if ext != ".obj":
        raise ValueError("sculptor exports .obj")
    vertices = ["v " + " ".join(map(str, xyz)) for xyz in art["vertices"]]
    faces = ["f " + " ".join(str(i + 1) for i in face) for face in art["triangles"]]
    return (
        "\n".join(["# PhiSculptor proposal", "o PhiSculptor", *vertices, *faces]) + "\n"
    ).encode()


DOMAIN = Domain(
    "sculptor",
    5,
    8,
    validate,
    sample,
    encode,
    target,
    decode,
    check,
    "radius_normalized_mae",
    export,
)
