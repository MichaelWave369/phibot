"""Backend-independent, proposal-only inference contract."""

from dataclasses import asdict, dataclass
from typing import Any, Protocol
import hashlib
import json
from pathlib import Path

PROTOCOL = "phibot.foundry.proposal.v1"
SPECIALISTS = {
    "designer": ("phidesign.brief.v1", "phidesign.ir.v1"),
    "architect": ("phiarchitect.program.v1", "phiarchitect.spatial-plan.v1"),
    "composer": ("phicomposer.brief.v1", "phicomposer.score.v1"),
    "engineer": ("phiengineer.requirements.v1", "phiengineer.design.v1"),
    "animator": ("phianimator.brief.v1", "phianimator.timeline.v1"),
    "sculptor": ("phisculptor.brief.v1", "phisculptor.mesh.v1"),
    "developer": ("phideveloper.spec.v1", "phideveloper.patch.v1"),
    "scientist": ("phiscientist.question.v1", "phiscientist.study.v1"),
    "orchestrator": ("phiorchestrator.objective.v1", "phiorchestrator.plan.v1"),
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_bytes(path, limit=2_000_000):
    with Path(path).open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("input exceeds size limit")
    return data


def parse(data):
    def pairs(entries):
        result = {}
        for key, value in entries:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    def nonfinite(value):
        raise ValueError(f"invalid JSON constant: {value}")

    return json.loads(data, object_pairs_hook=pairs, parse_constant=nonfinite)


@dataclass(frozen=True)
class Proposal:
    specialist: str
    model_version: str
    checkpoint_sha256: str
    input_sha256: str
    artifact: dict
    artifact_sha256: str
    schema: str = PROTOCOL
    state: str = "PROPOSED"
    authority: str = "none"

    def to_dict(self):
        return asdict(self)


class ArtifactModel(Protocol):
    """Only structured data passes this interface. No tools, credentials or grants."""

    specialist: str
    version: str
    checkpoint_sha256: str

    def infer(self, intent: dict[str, Any]) -> dict[str, Any]: ...


def propose(model: ArtifactModel, intent: dict) -> Proposal:
    if model.specialist not in SPECIALISTS:
        raise ValueError("unknown specialist")
    brief_schema, artifact_schema = SPECIALISTS[model.specialist]
    if not isinstance(intent, dict) or intent.get("schema") != brief_schema:
        raise ValueError("unsupported intent schema")
    snapshot = canonical(intent)
    artifact = parse(canonical(model.infer(parse(snapshot))))
    if not isinstance(artifact, dict) or artifact.get("schema") != artifact_schema:
        raise ValueError("unsupported artifact schema")
    return Proposal(model.specialist, model.version, model.checkpoint_sha256,
                    digest(snapshot), artifact, digest(canonical(artifact)))
