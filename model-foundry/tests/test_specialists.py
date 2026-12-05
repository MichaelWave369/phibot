from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from foundry import canonical, digest, parse, propose
from specialists.__main__ import artifact
from specialists.evaluate import evaluate
from specialists.registry import DOMAINS
from specialists.runtime import Specialist
from specialists.train import CONFIG, load_config, partitions, train

ROOT = Path(__file__).resolve().parents[1]
TAMPERS = {
    "architect": ("entrance_m", [6, 6]),
    "composer": ("ticks_per_beat", 120),
    "engineer": ("resistor_ohm", 1),
    "animator": ("duration_ms", 30),
    "sculptor": ("triangles", [[0, 0, 0]] * 256),
    "developer": ("source", "import os"),
    "scientist": ("points_total", 9000),
    "orchestrator": ("makespan", -1),
}


class SpecialistTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.run_dir = Path(cls.temp.name)
        cls.config = load_config(CONFIG)
        cls.config.update(train_rows=64, validation_rows=18, test_rows=18, epochs=3)
        cls.examples = {}
        for name, domain in DOMAINS.items():
            train(domain, cls.config, cls.run_dir / name)
            cls.examples[name] = parse(
                (ROOT / "examples/specialists" / f"{name}.json").read_bytes()
            )

    def test_reloaded_checkpoints_generate_valid_unauthorized_artifacts(self):
        for name, domain in DOMAINS.items():
            with self.subTest(name=name):
                model = Specialist(domain, self.run_dir / name)
                intent = self.examples[name]
                first = propose(model, intent)
                self.assertEqual(first, propose(model, intent))
                self.assertEqual(first.authority, "none")
                self.assertEqual(first.state, "PROPOSED")
                self.assertEqual(first.artifact_sha256, digest(canonical(first.artifact)))
                self.assertEqual(first.artifact["schema"], domain.artifact_schema)
                self.assertIn(domain.metric, domain.check(intent, first.artifact))
                self.assertEqual(artifact(domain, first.to_dict(), intent), first.artifact)

    def test_domain_validators_refuse_mutated_artifacts_and_briefs(self):
        for name, domain in DOMAINS.items():
            with self.subTest(name=name):
                model = Specialist(domain, self.run_dir / name)
                intent = self.examples[name]
                made = model.infer(intent)
                key, value = TAMPERS[name]
                bad = {**made, key: value}
                with self.assertRaises(ValueError):
                    domain.check(intent, bad)
                with self.assertRaises(ValueError):
                    model.infer({**intent, "execute": True})
                proposal = propose(model, intent).to_dict()
                proposal["authority"] = "admin"
                with self.assertRaises(ValueError):
                    artifact(domain, proposal, intent)

    def test_disjoint_and_reproducible_partitions(self):
        for name, domain in DOMAINS.items():
            with self.subTest(name=name):
                data = partitions(domain, self.config)
                refs = [canonical(x) for split in data.values() for x in split]
                self.assertEqual(len(set(refs)), 100)
                self.assertEqual(data, partitions(domain, self.config))

    def test_checkpoint_integrity_and_cross_specialist_refusal(self):
        with self.assertRaises(ValueError):
            Specialist(DOMAINS["composer"], self.run_dir / "architect")
        arch = DOMAINS["architect"]
        with self.assertRaisesRegex(ValueError, "caller pin"):
            Specialist(arch, self.run_dir / "architect", pin="0" * 64)
        directory = self.run_dir / "replay"
        original = Specialist(arch, self.run_dir / "architect")
        self.assertEqual(original.checkpoint_sha256, train(arch, self.config, directory))
        path = directory / "weights.json"
        path.write_bytes(path.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            Specialist(arch, directory)

    def test_holdout_metrics_and_actual_learned_changes(self):
        for name, domain in DOMAINS.items():
            with self.subTest(name=name):
                trained = Specialist(domain, self.run_dir / name)
                report = evaluate(trained)
                self.assertEqual(report["test_count"], 18)
                self.assertEqual(report["checkpoint_sha256"], trained.checkpoint_sha256)
                self.assertTrue({"learned", "ridge", "random"}.issubset(report["comparison"]))
                self.assertEqual(report["comparison"]["learned"]["valid_fraction"], 1)
                self.assertGreater(
                    np.ptp(trained.predict([domain.encode(self.examples[name])])), 1e-6
                )

    def test_exports_are_local_domain_formats(self):
        for name, extension, magic in (
            ("architect", ".svg", b"<svg"),
            ("composer", ".mid", b"MThd"),
            ("animator", ".svg", b"<svg"),
            ("sculptor", ".obj", b"# PhiSculptor"),
            ("developer", ".diff", b"--- a/helper.py"),
            ("engineer", ".cir", b"* PhiEngineer"),
        ):
            with self.subTest(name=name):
                domain = DOMAINS[name]
                intent = self.examples[name]
                doc = Specialist(domain, self.run_dir / name).infer(intent)
                domain.check(intent, doc)
                self.assertTrue(domain.export(doc, extension).startswith(magic))

    def test_dependency_and_mesh_integrity(self):
        for name in ("sculptor", "orchestrator"):
            intent = self.examples[name]
            domain = DOMAINS[name]
            proposal = Specialist(domain, self.run_dir / name).infer(intent)
            damaged = deepcopy(proposal)
            if name == "sculptor":
                damaged["triangles"][0].reverse()
            else:
                assignment = damaged["assignments"][-1]
                assignment["end"] -= assignment["start"]
                assignment["start"] = 0
            with self.assertRaises(ValueError):
                domain.check(intent, damaged)


if __name__ == "__main__":
    unittest.main()
