"""Eight-beat, diatonic monophonic composition with MIDI export."""

import math
from struct import pack

from foundry import SPECIALISTS
from .domain import Domain, choice, fields, integer, list_of, mean_absolute, real, rounded, schema

BRIEF, ARTIFACT = SPECIALISTS["composer"]
SCALES = {"major": (0, 2, 4, 5, 7, 9, 11), "minor": (0, 2, 3, 5, 7, 8, 10)}
NOTES = 8


def validate(intent):
    fields(intent, "schema root tempo mode energy contour swing")
    schema(intent, BRIEF)
    integer(intent["root"], 48, 72)
    integer(intent["tempo"], 60, 160)
    choice(intent["mode"], SCALES)
    for key in ("energy", "contour", "swing"):
        real(intent[key], 0, 1)
    return intent


def sample(rng):
    return {
        "schema": BRIEF,
        "root": int(rng.integers(48, 73)),
        "tempo": int(rng.integers(60, 161)),
        "mode": "major" if rng.random() < 0.5 else "minor",
        **{key: rounded(rng.random()) for key in ("energy", "contour", "swing")},
    }


def encode(i):
    return [
        (i["root"] - 48) / 24,
        (i["tempo"] - 60) / 100,
        float(i["mode"] == "minor"),
        i["energy"],
        i["contour"],
        i["swing"],
    ]


def target(i):
    energy, contour, swing = (i[k] for k in ("energy", "contour", "swing"))
    base = (0.12, 0.26, 0.32, 0.38, 0.48, 0.33, 0.31, 0)
    tone = float(i["mode"] == "minor")
    pitch = [
        max(
            0,
            p
            + math.sin(step / 7 * math.pi) * (0.32 * contour - 0.12 * tone)
            + (step % 2) * 0.15 * energy,
        )
        for step, p in enumerate(base)
    ]
    gate = [0.76 - 0.36 * energy + 0.08 * math.cos(step * 1.8 + swing) for step in range(NOTES)]
    dynamics = [
        0.38 + 0.38 * energy + (0.14 if step in (0, 4) else 0) - 0.07 * (step % 2)
        for step in range(NOTES)
    ]
    return [*pitch, *gate, *dynamics]


def pitches(i):
    root, steps = i["root"], SCALES[i["mode"]]
    return [root + 12 * (n // 7) + steps[n % 7] for n in range(15)]


def decode(i, y):
    notes = pitches(i)
    events = []
    for step in range(NOTES):
        p = notes[round(y[step] * 14)] if step < NOTES - 1 else notes[0]
        events.append(
            {
                "tick": step * 480 + round((step % 2) * 90 * i["swing"]),
                "length": 105 + round(y[step + 8] * 230),
                "pitch": p,
                "velocity": 38 + round(y[step + 16] * 80),
            }
        )
    return {
        "schema": ARTIFACT,
        "tempo": i["tempo"],
        "root": i["root"],
        "mode": i["mode"],
        "ticks_per_beat": 480,
        "events": events,
    }


def check(i, art):
    fields(art, "schema tempo root mode ticks_per_beat events")
    schema(art, ARTIFACT)
    if [art[k] for k in ("tempo", "root", "mode", "ticks_per_beat")] != [
        i["tempo"],
        i["root"],
        i["mode"],
        480,
    ]:
        raise ValueError("score header does not match brief")
    ending = 0
    degrees = []
    allowed = pitches(i)
    for event in list_of(art["events"], NOTES):
        fields(event, "tick length pitch velocity")
        tick = integer(event["tick"], ending, 3839)
        length = integer(event["length"], 80, 3840 - tick)
        p = integer(event["pitch"], 0, 127)
        integer(event["velocity"], 1, 127)
        if p not in allowed:
            raise ValueError("out-of-scale pitch")
        degrees.append(allowed.index(p) / 14)
        ending = tick + length
    if degrees[-1] != 0:
        raise ValueError("expected tonic resolution")
    return {"melody_degree_mae": mean_absolute(degrees, target(i)[:8])}


def vlq(value):
    encoded = [value & 127]
    value >>= 7
    while value:
        encoded.append((value & 127) | 128)
        value >>= 7
    return bytes(reversed(encoded))


def export(art, ext):
    if ext != ".mid":
        raise ValueError("composer exports .mid")
    tempo = round(60_000_000 / art["tempo"]).to_bytes(3, "big")
    track = bytearray(b"\x00\xff\x51\x03" + tempo)
    clock = 0
    for event in art["events"]:
        track.extend(vlq(event["tick"] - clock) + bytes((144, event["pitch"], event["velocity"])))
        track.extend(vlq(event["length"]) + bytes((128, event["pitch"], 0)))
        clock = event["tick"] + event["length"]
    track.extend(b"\x00\xff\x2f\x00")
    return b"MThd" + pack(">IHHH", 6, 0, 1, 480) + b"MTrk" + pack(">I", len(track)) + track


DOMAIN = Domain(
    "composer", 6, 24, validate, sample, encode, target, decode, check, "melody_degree_mae", export
)
