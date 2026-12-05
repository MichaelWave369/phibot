"""Holdout evaluation through independent deterministic measurements."""
import numpy as np

from foundry import canonical, digest, parse
from .corpus import features, partition, slots, teacher
from .design import METRICS, critique, critic_features, decode
from .network import verified
from .train import examples


def grid(layout):
    row = [.075, .075, .85, .85, .08, .09, .12, .92, .94, .97, .34, .64, .72, .64]
    return np.asarray([row for _ in layout], dtype=np.float32)


def random_rows(layout, rng):
    # Same role grammar, and the same decoder. Randomized design factors
    # include positions, extents, colors and typography.
    return rng.uniform(.03, .97, size=(len(layout), 14))


def observed_metrics(doc, intent):
    try:
        return critique(doc, intent)["metrics"]
    except ValueError:
        return {key: 0. for key in METRICS}


def average(values):
    relevant = [x for x in values if x is not None]
    return round(float(np.mean(relevant)), 6) if relevant else None


def diversity(model, intent):
    samples, geometry, palettes = [], [], []
    for j in range(6):
        doc = model.infer({**intent, "seed": (intent["seed"] + j) % (2**31)})
        samples.append(digest(canonical(doc)))
        geometry.append([v for el in doc["elements"] for v in el["box"]])
        keys = [doc["canvas"]["background"],
                *[(el["fill"]["from"] if type(el["fill"]) is dict else el["fill"])
                  for el in doc["elements"]]]
        palettes.append([int(c[i:i+2], 16)/255 for c in keys for i in (1, 3, 5)])
    return len(set(samples)), float(np.std(geometry, axis=0).mean()), float(np.std(palettes, axis=0).mean())


def evaluate(model, run):
    config = parse(verified(run / "train-config.json", model.manifest["train_config_sha256"]))
    provenance = parse(verified(run / "dataset.json", model.manifest["dataset_sha256"]))
    rows = partition(config["seed"], "test", config["test_families"])
    brief_hash = digest(canonical(rows))
    if brief_hash != provenance["partitions"]["test"]["brief_sha256"]:
        raise ValueError("holdout fingerprint does not match dataset manifest")
    rng = np.random.default_rng(config["seed"] + 91)
    results = {key: [] for key in ("learned_initial", "learned_refined", "fixed_grid",
                                   "fixed_grid_refined", "randomized")}
    losses = {key: [] for key in ("learned_initial", "fixed_grid", "randomized")}
    critic_order, improvement = [], []
    for _, intent, layout, target, valid, _, bad in examples(rows):
        predictions = {"learned_initial": model.predict_design(intent, layout),
                       "fixed_grid": grid(layout), "randomized": random_rows(layout, rng)}
        designs = {}
        for name, prediction in predictions.items():
            losses[name].append(float(np.mean(np.abs(prediction - target))))
            designs[name] = decode(intent, layout, prediction)
        designs["learned_refined"], trace = model.refine(designs["learned_initial"], intent)
        designs["fixed_grid_refined"], _ = model.refine(designs["fixed_grid"], intent)
        improvement.append(bool(trace))
        for name, doc in designs.items():
            results[name].append(observed_metrics(doc, intent))
        scores = model.predict_critic(np.asarray(
            [critic_features(critique(doc, intent), doc) for doc in (valid, bad)]))
        critic_order.append(1. if scores[0] > scores[1] else .5 if scores[0] == scores[1] else 0.)
    samples = [diversity(model, intent) for _, intent in rows[::2][:9]]
    return {
        "schema": "phidesign.evaluation.v1", "checkpoint_sha256": model.checkpoint_sha256,
        "backend": "rust" if model.native else "numpy",
        "test_partition_sha256": brief_hash, "test_families": len(rows)//2,
        "test_briefs": len(rows), "authorizes_actions": False,
        "results": {name: {**{metric: average([row[metric] for row in metrics])
                               for metric in METRICS},
                           "mean_abs_teacher_feature_error": average(losses.get(name, []))}
                    for name, metrics in results.items()},
        "critic_mutation_order_accuracy_ties_half": average(critic_order),
        "refinement_changed_fraction": average(improvement),
        "diversity": {"briefs": len(samples), "seeds_per_brief": 6,
                      "distinct_artifact_min": min(s[0] for s in samples),
                      "mean_bbox_seed_stddev": average([s[1] for s in samples]),
                      "mean_rgb_seed_stddev": average([s[2] for s in samples])},
        "notes": ["Fixed grid and random share role grammar and renderer with learned model.",
                  "Geometric metrics are not human aesthetic ratings.",
                  "Teacher error is mean absolute error across normalized learned design factors.",
                  "Null metrics are not applicable. Means exclude nonapplicable briefs."],
    }


def parity(reference, native, seed=369):
    maximum, count = 0., 0
    for _, intent in partition(seed, "test", 9):
        layout = slots(intent)
        inputs = features(intent, layout)
        first = reference.predict("designer", inputs)
        second = native.predict("designer", inputs)
        doc = decode(intent, layout, second)
        svg_size = len(native.render(doc))
        if not svg_size:
            raise ValueError("native-composed artifact did not render")
        for head, rows in (("designer", inputs),
                           ("critic", np.asarray([critic_features(critique(doc, intent), doc)]))):
            error = float(np.max(np.abs(reference.predict(head, rows) - native.predict(head, rows))))
            maximum = max(maximum, error)
            count += len(rows)
    if maximum > 2e-6:
        raise ValueError(f"native parity threshold failed: {maximum}")
    return {"schema": "phidesign.native-parity.v1", "checkpoint_sha256": native.checkpoint_sha256,
            "evaluated_feature_rows": count, "max_abs_difference": maximum, "tolerance": 2e-6,
            "rendered_native_artifacts": 18}
