"""CPU fitting and seeded partition generation for the Foundry specialists."""

import argparse
import os
from pathlib import Path
import platform
import time

if __name__ == "__main__":
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["OMP_NUM_THREADS"] = "1"

import numpy as np

from foundry import canonical, digest, parse, read_bytes
from phidesigner.network import MANIFEST, MLP
from phidesigner.train import fit, write_json
from . import VERSION
from .domain import fields, integer, real
from .registry import DOMAINS
from .runtime import CHECKPOINT, widths

CONFIG = Path(__file__).with_name("config.json")
CONFIG_SCHEMA = "phibot.foundry.specialist-training.v1"
DATASET_SCHEMA = "phibot.foundry.specialist-dataset.v1"
SPLITS = ("train", "validation", "test")
DATASET_GENERATOR = "foundry-specialist-procedural.v1"


def load_config(path):
    config = parse(read_bytes(path, 8192))
    fields(config, "schema seed train_rows validation_rows test_rows epochs batch learning_rate")
    if config["schema"] != CONFIG_SCHEMA:
        raise ValueError("unsupported training recipe")
    for key, lo, hi in (
        ("seed", 0, 2**31 - 1),
        ("train_rows", 32, 10000),
        ("validation_rows", 8, 2000),
        ("test_rows", 8, 2000),
        ("epochs", 1, 400),
        ("batch", 8, 2048),
    ):
        integer(config[key], lo, hi)
    real(config["learning_rate"], 0.00001, 0.03)
    return config


def seed(config, domain):
    return [config["seed"], *domain.name.encode("ascii")]


def partitions(domain, config):
    dataset = {}
    seen = set()
    for split in SPLITS:
        rng = np.random.default_rng(
            np.random.SeedSequence([*seed(config, domain), SPLITS.index(split)])
        )
        want = config[f"{split}_rows"]
        accepted = []
        for _ in range(want * 6):
            if len(accepted) == want:
                break
            intent = domain.validate(domain.sample(rng))
            # Unique exact structured briefs across the three splits.
            ident = digest(canonical(intent))
            if ident not in seen:
                seen.add(ident)
                accepted.append(intent)
        if len(accepted) != want:
            raise RuntimeError("cannot populate distinct partition")
        dataset[split] = accepted
    return dataset


def tensors(domain, rows):
    inputs = np.asarray([domain.encode(i) for i in rows], dtype="<f4")
    targets = np.asarray([domain.target(i) for i in rows], dtype="<f4")
    if (
        inputs.shape != (len(rows), domain.input_size)
        or targets.shape != (len(rows), domain.output_size)
        or not np.isfinite(inputs).all()
        or not np.isfinite(targets).all()
        or (np.abs(inputs) > 8).any()
        or (targets < 0).any()
        or (targets > 1).any()
    ):
        raise ValueError("invalid corpus feature or supervision tensor")
    return inputs, targets


def train(domain, config, out):
    started = time.monotonic()
    out.mkdir(parents=True, exist_ok=False)
    rows = partitions(domain, config)
    sets = {k: tensors(domain, rows[k]) for k in ("train", "validation")}
    provenance = {
        "schema": DATASET_SCHEMA,
        "specialist": domain.name,
        "generator": DATASET_GENERATOR,
        "license": "MIT",
        "origin": "Original procedural examples",
        "seed_components": seed(config, domain),
        "partitions": {},
    }
    for name, items in rows.items():
        details = {"count": len(items), "brief_sha256": digest(canonical(items))}
        if name in sets:
            details["arrays"] = [
                {
                    "shape": list(a.shape),
                    "dtype": "little-endian float32",
                    "sha256": digest(a.tobytes(order="C")),
                }
                for a in sets[name]
            ]
        provenance["partitions"][name] = details
    dataset_hash = write_json(out / "dataset.json", provenance)
    config_hash = write_json(out / "train-config.json", config)
    rng = np.random.default_rng(np.random.SeedSequence([*seed(config, domain), 96]))
    model = MLP.initialize(widths(domain), rng)
    curve = fit(
        model,
        sets["train"],
        sets["validation"],
        config["epochs"],
        config,
        rng,
        np.ones(domain.output_size, dtype=np.float32),
    )
    count = sum(p.size for p in model.parameters)
    pin = write_json(
        out / "weights.json",
        {"schema": CHECKPOINT, "specialist": domain.name, "layers": model.dump()},
    )
    training_hash = write_json(
        out / "training.json",
        {
            "schema": "phibot.foundry.specialist-fit.v1",
            "specialist": domain.name,
            "checkpoint_sha256": pin,
            "dataset_sha256": dataset_hash,
            "train_config_sha256": config_hash,
            "device": "cpu",
            "python": platform.python_version(),
            "numpy": np.__version__,
            "machine": platform.machine(),
            "parameters": count,
            "seconds": round(time.monotonic() - started, 4),
            **curve,
        },
    )
    write_json(
        out / "manifest.json",
        {
            "schema": MANIFEST,
            "specialist": domain.name,
            "version": VERSION,
            "state": "research",
            "authority": "none",
            "intent_schema": domain.schema,
            "artifact_schema": domain.artifact_schema,
            "checkpoint_format": CHECKPOINT,
            "parameters": count,
            "checkpoint_sha256": pin,
            "train_config_sha256": config_hash,
            "dataset_sha256": dataset_hash,
            "training_receipt_sha256": training_hash,
        },
    )
    return pin


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("specialist", choices=[*DOMAINS, "all"])
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        config = load_config(args.config)
        selected = DOMAINS.values() if args.specialist == "all" else (DOMAINS[args.specialist],)
        for domain in selected:
            pin = train(domain, config, args.out / domain.name)
            print(domain.name, pin, flush=True)
    except (ValueError, OSError, RuntimeError) as exc:
        parser.exit(2, f"specialists train: {exc}\n")


if __name__ == "__main__":
    main()
