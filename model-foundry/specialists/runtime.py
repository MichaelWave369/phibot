"""Shared runtime for independently trained and fingerprinted domain models."""

from pathlib import Path
import subprocess

import numpy as np

from foundry import canonical, parse, read_bytes
from phidesigner.network import MLP, MANIFEST, verified
from . import VERSION

CHECKPOINT = "phibot.foundry.mlp.f32.v1"


def widths(domain):
    return domain.input_size, 48, 48, domain.output_size


class Specialist:
    version = VERSION

    def __init__(self, domain, run, native=None, pin=None):
        self.domain = domain
        self.specialist = domain.name
        self.run = Path(run)
        self.manifest = parse(read_bytes(self.run / "manifest.json", 8192))
        expected = {
            "schema": MANIFEST,
            "specialist": domain.name,
            "version": VERSION,
            "state": "research",
            "authority": "none",
            "artifact_schema": domain.artifact_schema,
            "intent_schema": domain.schema,
            "checkpoint_format": CHECKPOINT,
        }
        if type(self.manifest) is not dict or any(
            self.manifest.get(k) != v for k, v in expected.items()
        ):
            raise ValueError("manifest identity mismatch")
        self.checkpoint_sha256 = self.manifest.get("checkpoint_sha256")
        if pin is not None and self.checkpoint_sha256 != pin:
            raise ValueError("checkpoint differs from caller pin")
        self.path = (self.run / "weights.json").resolve()
        data = parse(verified(self.path, self.checkpoint_sha256))
        if (
            type(data) is not dict
            or set(data) != {"schema", "specialist", "layers"}
            or data["schema"] != CHECKPOINT
            or data["specialist"] != domain.name
        ):
            raise ValueError("unsupported specialist checkpoint")
        self.model = MLP.load(data["layers"], widths(domain))
        if sum(p.size for p in self.model.parameters) != self.manifest.get("parameters"):
            raise ValueError("parameter count mismatch")
        self.native = Path(native).resolve(strict=True) if native else None

    def predict(self, rows):
        matrix = np.asarray(rows, dtype=np.float32)
        if (
            matrix.ndim != 2
            or matrix.shape[1] != self.domain.input_size
            or len(matrix) == 0
            or not np.isfinite(matrix).all()
            or (np.abs(matrix) > 8).any()
        ):
            raise ValueError("unexpected feature matrix")
        if self.native is None:
            return self.model.predict(matrix)
        # Each native request is bounded, including large holdout batches.
        chunks = []
        for offset in range(0, len(matrix), 128):
            block = matrix[offset : offset + 128]
            proc = subprocess.run(
                [str(self.native), str(self.path), self.checkpoint_sha256, self.specialist],
                input=canonical(block.tolist()),
                capture_output=True,
                check=False,
                timeout=8,
            )
            if proc.returncode:
                raise ValueError(
                    "native inference failed: " + proc.stderr.decode(errors="replace")[:240]
                )
            result = np.asarray(parse(proc.stdout), dtype=np.float32)
            if (
                result.shape != (len(block), self.domain.output_size)
                or not np.isfinite(result).all()
                or (result < 0).any()
                or (result > 1).any()
            ):
                raise ValueError("invalid native inference output")
            chunks.append(result)
        return np.concatenate(chunks, axis=0)

    def infer(self, intent):
        accepted = self.domain.validate(intent)
        row = self.predict([self.domain.encode(accepted)])[0]
        return self.domain.decode(accepted, row)
