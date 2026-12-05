"""Learn to identify one of eight pure integer helper expressions from I/O examples."""

import ast
from difflib import unified_diff
import math
import operator

from foundry import SPECIALISTS
from .domain import Domain, fields, integer, list_of, schema

BRIEF, ARTIFACT = SPECIALISTS["developer"]
OPERATIONS = (
    ("a + b", operator.add),
    ("a - b", operator.sub),
    ("a * b", operator.mul),
    ("min(a, b)", min),
    ("max(a, b)", max),
    ("abs(a - b)", lambda a, b: abs(a - b)),
    ("a % (abs(b) + 1)", lambda a, b: a % (abs(b) + 1)),
    ("a * a + b * b", lambda a, b: a * a + b * b),
)
ANCHORS = ((3, -2), (-4, 2), (-2, -5))
KEYS = {ast.dump(ast.parse(expr, mode="eval").body): fn for expr, fn in OPERATIONS}
INITIAL = "def solve(a: int, b: int) -> int:\n    raise NotImplementedError\n"
PATH = "helper.py"


def validate(i):
    fields(i, "schema examples")
    schema(i, BRIEF)
    seen = set()
    for index, row in enumerate(list_of(i["examples"], 6)):
        a, b, n = list_of(row, 3)
        integer(a, -12, 12)
        integer(b, -12, 12)
        integer(n, -288, 288)
        if (a, b) in seen or (index < 3 and (a, b) != ANCHORS[index]):
            raise ValueError("expected distinct operands beginning with the three diagnostic pairs")
        seen.add((a, b))
    return i


def sample(rng):
    _, fn = OPERATIONS[int(rng.integers(len(OPERATIONS)))]
    pairs = list(ANCHORS)
    while len(pairs) < 6:
        pair = tuple(int(a) for a in rng.integers(-12, 13, 2))
        if pair not in pairs:
            pairs.append(pair)
    return {"schema": BRIEF, "examples": [[a, b, fn(a, b)] for a, b in pairs]}


def encode(i):
    return [f for a, b, n in i["examples"] for f in (a / 12, b / 12, math.asinh(n / 2) / 6)]


def target(i):
    matches = [all(fn(a, b) == y for a, b, y in i["examples"]) for _, fn in OPERATIONS]
    if sum(matches) != 1:
        raise ValueError("corpus examples must identify one operation")
    return [float(ok) for ok in matches]


def source(expression):
    return "def solve(a: int, b: int) -> int:\n    return " + expression + "\n"


def diff(replacement):
    lines = unified_diff(
        INITIAL.splitlines(keepends=True),
        replacement.splitlines(keepends=True),
        fromfile="a/" + PATH,
        tofile="b/" + PATH,
    )
    return "".join(lines)


def decode(i, y):
    expression = OPERATIONS[max(range(len(y)), key=lambda n: y[n])][0]
    replacement = source(expression)
    return {
        "schema": ARTIFACT,
        "language": "python",
        "path": PATH,
        "source": replacement,
        "unified_diff": diff(replacement),
    }


def patch_function(art):
    fields(art, "schema language path source unified_diff")
    schema(art, ARTIFACT)
    if (
        art["language"] != "python"
        or art["path"] != PATH
        or type(art["source"]) is not str
        or len(art["source"]) > 130
    ):
        raise ValueError("invalid helper patch")
    try:
        tree = ast.parse(art["source"])
    except SyntaxError as exc:
        raise ValueError("malformed helper") from exc
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        raise ValueError("expected one function definition")
    func = tree.body[0]
    if len(func.body) != 1 or not isinstance(func.body[0], ast.Return):
        raise ValueError("expected one expression")
    key = ast.dump(func.body[0].value)
    expression = ast.unparse(func.body[0].value)
    if (
        key not in KEYS
        or art["source"] != source(expression)
        or art["unified_diff"] != diff(art["source"])
    ):
        raise ValueError("patch is outside the fixed arithmetic language")
    return KEYS[key]


def check(i, art):
    candidate = patch_function(art)
    error = 1 - float(all(candidate(a, b) == want for a, b, want in i["examples"]))
    result = {"spec_failure": error}
    matches = [fn for _, fn in OPERATIONS if all(fn(a, b) == y for a, b, y in i["examples"])]
    if len(matches) == 1:
        probes = ((-11, 7), (0, -3), (6, 6), (10, -4), (12, -9), (-8, -12))
        result["hidden_probe_accuracy"] = sum(
            candidate(a, b) == matches[0](a, b) for a, b in probes
        ) / len(probes)
    return result


def export(art, ext):
    if ext != ".diff":
        raise ValueError("developer exports .diff")
    return art["unified_diff"].encode()


DOMAIN = Domain(
    "developer", 18, 8, validate, sample, encode, target, decode, check, "spec_failure", export
)
