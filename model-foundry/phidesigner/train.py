"""Seeded CPU training. Run as python -m phidesigner.train."""
import argparse
from copy import deepcopy
import os

# A fixed BLAS thread count keeps this recipe fast for small batches.
if __name__ == "__main__":
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["OMP_NUM_THREADS"] = "1"

import platform
from pathlib import Path
import time

import numpy as np

from foundry import canonical, digest, parse, read_bytes
from . import VERSION
from .corpus import bounded, features, partition, provenance, slots, teacher
from .design import critique, critic_features, decode, project
from .ir import IR
from .network import CHECKPOINT, MANIFEST, MLP, SHAPES, checkpoint


def write_json(path, value):
    data = canonical(value) + b"\n"
    with path.open("xb") as stream:
        stream.write(data)
    return digest(data)


def load_config(path):
    data = parse(read_bytes(path, 8192))
    counts = {"seed": (0, 2**31-1), "train_families": (9, 10000),
              "validation_families": (9, 1000), "test_families": (9, 1000),
              "design_epochs": (1, 400), "critic_epochs": (1, 400), "batch": (8, 2048)}
    if (type(data) is not dict or set(data) != {"schema", "learning_rate", *counts} or
            data["schema"] != "phidesign.train.v1" or
            not bounded(data["learning_rate"], .00001, .03)):
        raise ValueError("invalid training config")
    for key, (low, high) in counts.items():
        if type(data[key]) is not int or not low <= data[key] <= high:
            raise ValueError(f"invalid {key}")
    return data


FLAWS = ("overlap", "misalignment", "contrast", "hierarchy", "density", "spacing")


def corrupt(doc, flaw):
    draft = deepcopy(doc)
    elements = draft["elements"]
    text = [e for e in elements if e["kind"] == "text"]
    if flaw == "contrast" and text:
        for el in text:
            el["fill"] = draft["canvas"]["background"]
    elif flaw == "hierarchy" and any(e["role"] == "title" for e in text):
        for el in text:
            if el["role"] == "title":
                el["typography"]["size"] = 4.
    elif flaw == "misalignment":
        for el in elements[1::2]:
            el["box"][0] += .13
    elif flaw == "density":
        for el in elements:
            el["box"][2] = min(el["box"][2] * 1.95, 1.)
            el["box"][3] = min(el["box"][3] * 1.65, 1.)
    elif flaw == "spacing":
        elements[1]["box"][0] = elements[0]["box"][0] + elements[0]["box"][2]
        elements[1]["box"][1] = elements[0]["box"][1]
    else:
        elements[1]["box"][:2] = elements[0]["box"][:2]
    return draft


def examples(rows):
    for family, intent in rows:
        layout = slots(intent)
        target = teacher(intent, layout)
        positive = project(decode(intent, layout, target), intent, 1.)
        # Each family contributes multiple examples, contained in its partition.
        index = (int(family.split(":")[1]) + intent["seed"] % 7) % len(FLAWS)
        yield family, intent, layout, target, positive, FLAWS[index], corrupt(positive, FLAWS[index])


def tensors(rows):
    design_x, design_y, critic_x, critic_y = [], [], [], []
    for _, intent, layout, target, positive, _, negative in examples(rows):
        design_x.extend(features(intent, layout))
        design_y.extend(target)
        for candidate in (positive, negative):
            metrics = critique(candidate, intent)
            signals = critic_features(metrics, candidate)
            # A continuous rule-quality target. Some synthetic mutations are
            # milder than others and some teacher examples have residual flags.
            weights = np.asarray([0, 1.5, 2, 1.1, 1, 1.4, .5, 1, 1, 1.2])
            quality = sum(v*w for v, w in zip(signals, weights)) / weights.sum()
            critic_x.append(signals)
            critic_y.append([quality])
    return {name: tuple(np.asarray(i, dtype="<f4") for i in arrays)
            for name, arrays in {"designer": (design_x, design_y),
                                 "critic": (critic_x, critic_y)}.items()}


def gradients(model, inputs, targets, loss_weights):
    values = model.cache(inputs)
    out = values[-1]
    error = 2 * (out - targets) * loss_weights / out.size
    error *= out * (1 - out)
    result = []
    for i in range(len(model.layers)-1, -1, -1):
        result[0:0] = [values[i].T @ error, error.sum(axis=0)]
        if i:
            error = (error @ model.layers[i][0].T) * (values[i] > 0)
    return result


def fit(model, training, validation, epochs, config, rng, loss_weights):
    x, y = training
    momentum = [np.zeros_like(p) for p in model.parameters]
    variance = [np.zeros_like(p) for p in model.parameters]
    best, best_epoch, best_loss, step, history = None, 0, float("inf"), 0, []
    for epoch in range(1, epochs+1):
        indices = rng.permutation(len(x))
        for start in range(0, len(x), config["batch"]):
            step += 1
            chosen = indices[start:start+config["batch"]]
            grads = gradients(model, x[chosen], y[chosen], loss_weights)
            for param, grad, m, v in zip(model.parameters, grads, momentum, variance):
                m[:] = .9*m + .1*grad
                v[:] = .999*v + .001*(grad*grad)
                param -= config["learning_rate"] * (m / (1-.9**step)) / (
                    np.sqrt(v/(1-.999**step)) + 1e-8)
        train_loss = float(np.mean((model.predict(x) - y)**2 * loss_weights))
        val_loss = float(np.mean((model.predict(validation[0]) - validation[1])**2 * loss_weights))
        history.append({"epoch": epoch, "train_mse": train_loss, "validation_mse": val_loss})
        if val_loss < best_loss:
            best = [p.copy() for p in model.parameters]
            best_epoch, best_loss = epoch, val_loss
    for param, chosen in zip(model.parameters, best):
        param[:] = chosen
    return {"selected_epoch": best_epoch, "history": history}


def partitions(config):
    return {key: partition(config["seed"], key, config[f"{key}_families"])
            for key in ("train", "validation", "test")}


def train(config, out):
    started = time.monotonic()
    out.mkdir(parents=True, exist_ok=False)
    rows = partitions(config)
    prov = provenance(config["seed"], rows)
    # No test tensors participate in fitting or epoch selection.
    training, validation = tensors(rows["train"]), tensors(rows["validation"])
    for name, dataset in (("train", training), ("validation", validation)):
        prov["partitions"][name]["training_arrays"] = {
            head: [{"shape": list(a.shape), "dtype": "little-endian float32",
                    "sha256": digest(a.tobytes(order="C"))} for a in arrays]
            for head, arrays in dataset.items()}
    config_hash = write_json(out / "train-config.json", config)
    dataset_hash = write_json(out / "dataset.json", prov)
    models, receipt = {}, {}
    for offset, (head, shape) in enumerate(SHAPES.items()):
        rng = np.random.default_rng(config["seed"]+offset)
        model = MLP.initialize(shape, rng)
        prefix = "design" if head == "designer" else "critic"
        loss_weights = np.asarray([2]*4 + [1]*9 + [2] if head == "designer" else [1],
                                  dtype=np.float32)
        receipt[head] = fit(model, training[head], validation[head], config[f"{prefix}_epochs"],
                            config, rng, loss_weights)
        models[head] = model
    weights = checkpoint(models)
    with (out / "weights.json").open("xb") as stream:
        stream.write(weights)
    weight_hash = digest(weights)
    count = sum(p.size for model in models.values() for p in model.parameters)
    receipt_hash = write_json(out / "training.json", {
        "schema": "phidesign.training-receipt.v1", "checkpoint_sha256": weight_hash,
        "train_config_sha256": config_hash, "dataset_sha256": dataset_hash,
        "parameters": count, "seconds": round(time.monotonic()-started, 3),
        "device": "CPU", "python": platform.python_version(), "numpy": np.__version__,
        "platform": platform.machine(), "heads": receipt,
    })
    write_json(out / "manifest.json", {
        "schema": MANIFEST, "specialist": "designer", "version": VERSION,
        "state": "research", "authority": "none", "artifact_schema": IR,
        "checkpoint_format": CHECKPOINT, "checkpoint_sha256": weight_hash,
        "parameters": count, "train_config_sha256": config_hash,
        "dataset_sha256": dataset_hash, "training_receipt_sha256": receipt_hash,
    })
    return weight_hash


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path(__file__).resolve().parents[1] / "train-config.json")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--dataset-only", action="store_true", help="emit a seeded corpus as JSON Lines")
    args = parser.parse_args()
    try:
        config = load_config(args.config)
        if args.dataset_only:
            with args.out.open("xb") as fp:
                for split, rows in partitions(config).items():
                    for family, intent, _, _, valid, flaw, bad in examples(rows):
                        fp.write(canonical({"split": split, "family": family, "brief": intent,
                                            "teacher": valid, "negative": bad, "mutation": flaw}) + b"\n")
        else:
            print(train(config, args.out))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"training: {exc}\n")


if __name__ == "__main__":
    main()
