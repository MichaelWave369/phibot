"""Held-out measurements with deterministic linear and randomized baselines."""

import numpy as np

from foundry import canonical, digest, parse
from phidesigner.network import verified
from .orchestrator import critical, problem
from .runtime import Specialist
from .train import partitions, seed, tensors


def ridge(training, test_x):
    x, y = training
    observed = np.column_stack((np.ones(len(x)), x))
    candidates = np.column_stack((np.ones(len(test_x)), test_x))
    regularization = 0.02 * np.eye(observed.shape[1])
    regularization[0, 0] = 0
    coefficients = np.linalg.solve(observed.T @ observed + regularization, observed.T @ y)
    return np.clip(candidates @ coefficients, 0, 1)


def measurements(domain, test, output):
    scores = {}
    valid = 0
    for intent, row in zip(test, output, strict=True):
        try:
            result = domain.check(intent, domain.decode(intent, row))
        except ValueError:
            continue
        valid += 1
        for k, v in result.items():
            scores.setdefault(k, []).append(v)
    return {
        "valid_fraction": round(valid / len(test), 6),
        **{k: round(float(np.mean(v)), 8) for k, v in scores.items()},
    }


def corpus_links(model):
    root = model.run
    cfg = parse(verified(root / "train-config.json", model.manifest["train_config_sha256"]))
    dataset = parse(verified(root / "dataset.json", model.manifest["dataset_sha256"]))
    fit = parse(verified(root / "training.json", model.manifest["training_receipt_sha256"]))
    if (
        fit["checkpoint_sha256"] != model.checkpoint_sha256
        or fit["dataset_sha256"] != model.manifest["dataset_sha256"]
        or fit["train_config_sha256"] != model.manifest["train_config_sha256"]
    ):
        raise ValueError("model receipts disagree")
    rows = partitions(model.domain, cfg)
    for split, items in rows.items():
        part = dataset["partitions"][split]
        if part["count"] != len(items) or part["brief_sha256"] != digest(canonical(items)):
            raise ValueError("procedural partition drift")
    return cfg, rows, dataset, fit


def evaluate(model):
    domain = model.domain
    cfg, rows, dataset, fit = corpus_links(model)
    test = rows["test"]
    x, y = tensors(domain, test)
    training = tensors(domain, rows["train"])
    recorded = dataset["partitions"]["train"]["arrays"]
    if any(
        record["sha256"] != digest(matrix.tobytes(order="C"))
        for record, matrix in zip(recorded, training, strict=True)
    ):
        raise ValueError("training tensor drift")
    rng = np.random.default_rng(np.random.SeedSequence([*seed(cfg, domain), 97]))
    candidates = {
        "learned": model.predict(x),
        "ridge": ridge(training, x),
        "random": rng.uniform(size=y.shape),
    }
    if domain.name == "orchestrator":
        basis = np.asarray([critical(*problem(i)[:2]) for i in test], dtype=float)
        candidates["critical_path"] = basis / 75
    return {
        "schema": "phibot.foundry.specialist-evaluation.v1",
        "specialist": domain.name,
        "checkpoint_sha256": model.checkpoint_sha256,
        "backend": "rust" if model.native else "numpy",
        "test_count": len(test),
        "split_sha256": dataset["partitions"]["test"]["brief_sha256"],
        "primary_metric": domain.metric,
        "lower_is_better": True,
        "comparison": {
            name: {
                "factor_mae": round(float(np.mean(np.abs(rows - y))), 8),
                **measurements(domain, test, rows),
            }
            for name, rows in candidates.items()
        },
        "selected_epoch": fit["selected_epoch"],
        "authority": "none",
    }


def parity(model):
    if model.native is None:
        raise ValueError("parity needs --native")
    domain = model.domain
    _, rows, _, _ = corpus_links(model)
    x, _ = tensors(domain, rows["test"])
    reference = Specialist(domain, model.run, pin=model.checkpoint_sha256)
    expected, actual = reference.predict(x), model.predict(x)
    delta = float(np.max(np.abs(expected - actual)))
    tolerance = 3e-6
    if delta > tolerance:
        raise ValueError(f"Rust parity tolerance exceeded: {delta}")
    checked = measurements(domain, rows["test"], actual)
    if checked["valid_fraction"] != 1:
        raise ValueError("native decoder failed structural checks")
    return {
        "schema": "phibot.foundry.specialist-parity.v1",
        "specialist": domain.name,
        "checkpoint_sha256": model.checkpoint_sha256,
        "rows": len(x),
        "max_abs_difference": delta,
        "tolerance": tolerance,
        "valid_fraction": checked["valid_fraction"],
        "domain_metrics": checked,
    }
