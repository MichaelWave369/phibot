"""Compact shared-slot MLP and design critic with an interoperable checkpoint."""
import re
from pathlib import Path
import subprocess

import numpy as np

from foundry import canonical, digest, parse, read_bytes
from . import VERSION
from .corpus import DESIGN_OUTPUTS, FEATURES, brief, features, slots
from .design import METRICS, critique, critic_features, decode, refine
from .ir import IR, svg

CHECKPOINT = "phidesign.mlp.f32.v1"
MANIFEST = "phibot.foundry.model.v1"
SHAPES = {"designer": (FEATURES, 64, 64, DESIGN_OUTPUTS),
          "critic": (len(METRICS) + 3, 24, 1)}
HEX = re.compile("[a-f0-9]{64}")


def sigmoid(x):
    return 1 / (1 + np.exp(-np.clip(x, -30, 30)))


class MLP:
    def __init__(self, layers):
        self.layers = layers

    @classmethod
    def initialize(cls, widths, rng):
        return cls([(rng.normal(0., (2/i)**.5, size=(i, o)).astype(np.float32),
                     np.zeros(o, dtype=np.float32)) for i, o in zip(widths, widths[1:])])

    @property
    def parameters(self):
        return [p for layer in self.layers for p in layer]

    def cache(self, x):
        activations = [x]
        for i, (w, b) in enumerate(self.layers):
            z = activations[-1] @ w + b
            activations.append(sigmoid(z) if i == len(self.layers)-1 else np.maximum(z, 0.))
        return activations

    def predict(self, x):
        return self.cache(x)[-1]

    def dump(self):
        return [{"weights": w.tolist(), "bias": b.tolist()} for w, b in self.layers]

    @classmethod
    def load(cls, serialized, widths):
        if type(serialized) is not list or len(serialized) != len(widths)-1:
            raise ValueError("unexpected layer count")
        layers = []
        for layer, i, o in zip(serialized, widths, widths[1:]):
            if type(layer) is not dict or set(layer) != {"weights", "bias"}:
                raise ValueError("invalid network layer")
            matrix, bias = layer["weights"], layer["bias"]
            if (type(matrix) is not list or len(matrix) != i or type(bias) is not list or
                    len(bias) != o or any(type(row) is not list or len(row) != o for row in matrix)):
                raise ValueError("checkpoint shape mismatch")
            if any(type(v) not in (float, int) or not -1000 <= v <= 1000
                   for row in [*matrix, bias] for v in row):
                raise ValueError("invalid parameter")
            layers.append((np.asarray(matrix, dtype=np.float32), np.asarray(bias, dtype=np.float32)))
        return cls(layers)


def checkpoint(models):
    return canonical({"schema": CHECKPOINT, "heads": {k: m.dump() for k, m in models.items()}}) + b"\n"


def verified(path, expected):
    if type(expected) is not str or not HEX.fullmatch(expected):
        raise ValueError("invalid manifest digest")
    data = read_bytes(path)
    if digest(data) != expected:
        raise ValueError(f"fingerprint mismatch: {Path(path).name}")
    return data


class Designer:
    specialist = "designer"
    version = VERSION

    def __init__(self, run, native=None, expected_checkpoint=None):
        run = Path(run)
        manifest = parse(read_bytes(run / "manifest.json", 8192))
        if (type(manifest) is not dict or manifest.get("schema") != MANIFEST or
                manifest.get("specialist") != self.specialist or manifest.get("version") != VERSION or
                manifest.get("artifact_schema") != IR or manifest.get("state") != "research" or
                manifest.get("authority") != "none" or manifest.get("checkpoint_format") != CHECKPOINT):
            raise ValueError("unsupported model manifest")
        self.checkpoint_sha256 = manifest.get("checkpoint_sha256")
        if expected_checkpoint is not None and expected_checkpoint != self.checkpoint_sha256:
            raise ValueError("checkpoint differs from caller pin")
        self.checkpoint_path = (run / "weights.json").resolve()
        data = parse(verified(self.checkpoint_path, self.checkpoint_sha256))
        if (type(data) is not dict or set(data) != {"schema", "heads"} or data["schema"] != CHECKPOINT or
                type(data["heads"]) is not dict or set(data["heads"]) != set(SHAPES)):
            raise ValueError("unsupported checkpoint format")
        self.models = {k: MLP.load(data["heads"][k], shape) for k, shape in SHAPES.items()}
        count = sum(p.size for model in self.models.values() for p in model.parameters)
        if manifest.get("parameters") != count:
            raise ValueError("parameter count does not match manifest")
        self.manifest = manifest
        self.native = Path(native).resolve(strict=True) if native else None

    def predict(self, head, rows):
        if not self.native:
            return self.models[head].predict(np.asarray(rows, dtype=np.float32))
        proc = subprocess.run([str(self.native), str(self.checkpoint_path), self.checkpoint_sha256, head],
                              input=canonical(rows.tolist()), capture_output=True, timeout=8, check=False)
        if proc.returncode:
            raise ValueError("native inference failed: " + proc.stderr.decode(errors="replace")[:240])
        result = np.asarray(parse(proc.stdout), dtype=np.float32)
        if (result.shape != (len(rows), SHAPES[head][-1]) or not np.isfinite(result).all() or
                not ((result >= 0) & (result <= 1)).all()):
            raise ValueError("invalid native prediction")
        return result

    def predict_design(self, intent, layout):
        return self.predict("designer", features(intent, layout))

    def predict_critic(self, rows):
        return self.predict("critic", rows).ravel()

    def infer(self, intent):
        intent = brief(intent)
        layout = slots(intent)
        return decode(intent, layout, self.predict_design(intent, layout))

    def refine(self, doc, intent):
        return refine(doc, brief(intent), self.predict_critic)

    def report(self, doc, intent=None):
        report = critique(doc, brief(intent) if intent is not None else None)
        inputs = np.asarray([critic_features(report, doc)])
        return {**report, "critic_score": round(float(self.predict_critic(inputs)[0]), 6)}

    def render(self, doc):
        return svg(doc)
