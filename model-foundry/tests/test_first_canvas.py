from collections import Counter
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

from foundry import SPECIALISTS, canonical, digest, parse, propose
from phidesigner.benchmark import evaluate
from phidesigner.corpus import OBJECTIVES, brief, partition, slots, teacher
from phidesigner.design import critique, decode
from phidesigner.ir import svg, validate
from phidesigner.network import Designer
from phidesigner.observatory import composition
from phidesigner.train import corrupt, load_config, train

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = parse((ROOT / "examples/poster.json").read_bytes())


class FirstCanvas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.run_dir = Path(cls.temp.name) / "trial"
        cls.config = load_config(ROOT / "train-config.json")
        cls.config.update(train_families=18, validation_families=9, test_families=9,
                          design_epochs=4, critic_epochs=4)
        cls.pin = train(cls.config, cls.run_dir)
        cls.model = Designer(cls.run_dir, expected_checkpoint=cls.pin)

    def test_brief_rejects_unversioned_extra_and_out_of_range_inputs(self):
        for changes in ({"action": "deploy"}, {"seed": True}, {"gap": float("nan")},
                        {"objective": []}, {"width": 999999}, {"contrast": 1},
                        {"schema": "phidesign.brief.v0"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.model.infer({**EXAMPLE, **changes})
        with self.assertRaises(ValueError):
            parse('{"seed":1,"seed":2}')

    def test_family_partition_and_all_objectives(self):
        groups = [partition(369, split, 18) for split in ("train", "validation", "test")]
        self.assertEqual(groups[0], partition(369, "train", 18))
        seen = set()
        for rows in groups:
            self.assertEqual(set(Counter(name for name, _ in rows).values()), {2})
            self.assertEqual(len(set(b["seed"] for _, b in rows)), 36)
            self.assertTrue(seen.isdisjoint(b["seed"] for _, b in rows))
            seen.update(b["seed"] for _, b in rows)
            self.assertEqual(set(b["objective"] for _, b in rows), set(OBJECTIVES))
        landscape = brief({**EXAMPLE, "objective": "responsive", "width": 960, "height": 600})
        portrait = {**landscape, "width": 600, "height": 960}
        self.assertTrue(any(s.count > 1 for s in slots(landscape)))
        self.assertTrue(all(s.count == 1 for s in slots(portrait)))

    def test_trained_checkpoint_is_reproducible_and_change_is_rejected(self):
        replay = Path(self.temp.name) / "replay"
        self.assertEqual(self.pin, train(self.config, replay))
        self.assertEqual((replay / "weights.json").read_bytes(),
                         (self.run_dir / "weights.json").read_bytes())
        weights = replay / "weights.json"
        weights.write_bytes(weights.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            Designer(replay)
        with self.assertRaisesRegex(ValueError, "caller pin"):
            Designer(self.run_dir, expected_checkpoint="0"*64)

    def test_live_proposal_is_replayable_and_has_no_authority(self):
        result = propose(self.model, EXAMPLE)
        self.assertEqual(result, propose(self.model, EXAMPLE))
        self.assertEqual(result.authority, "none")
        self.assertEqual(result.state, "PROPOSED")
        self.assertEqual(result.artifact_sha256, digest(canonical(result.artifact)))
        next_design = propose(self.model, {**EXAMPLE, "seed": EXAMPLE["seed"] + 1})
        self.assertNotEqual(result.artifact["elements"][0]["box"], next_design.artifact["elements"][0]["box"])
        self.assertEqual(result.artifact["schema"], SPECIALISTS["designer"][1])
        self.assertEqual(len(SPECIALISTS), 9)

    def test_ir_roundtrip_refuses_active_svg_content(self):
        doc = self.model.infer(EXAMPLE)
        self.assertEqual(doc, validate(parse(canonical(doc))))
        text = next(e for e in doc["elements"] if e["kind"] == "text")
        text["text"] = "<script>alert(1)</script>"
        data = svg(doc)
        self.assertNotIn("<script>", data)
        tree = ET.fromstring(data)
        self.assertIn(text["text"], "".join(tree.itertext()))
        text["fill"] = "url(https://example.test)"
        with self.assertRaises(ValueError):
            svg(doc)

    def test_quality_gate_keeps_joint_improvement_bounded(self):
        layout = slots(EXAMPLE)
        doc = decode(EXAMPLE, layout, teacher(EXAMPLE, layout))
        doc = corrupt(corrupt(doc, "overlap"), "contrast")
        initial = critique(doc, EXAMPLE)
        refined, trace = self.model.refine(doc, EXAMPLE)
        after = critique(refined, EXAMPLE)
        self.assertGreater(after["metrics"]["contrast"], initial["metrics"]["contrast"])
        self.assertGreater(after["metrics"]["overlap_free"], initial["metrics"]["overlap_free"])
        self.assertLessEqual(len(trace), 2)
        with self.assertRaises(ValueError):
            self.model.refine(doc, {**EXAMPLE, "width": 790})

    def test_holdout_and_observatory_use_the_fitted_checkpoint(self):
        receipt = evaluate(self.model, self.run_dir)
        self.assertEqual(receipt["test_briefs"], 18)
        self.assertFalse(receipt["authorizes_actions"])
        self.assertEqual(receipt["results"]["learned_initial"]["valid"], 1.)
        self.assertEqual(receipt["checkpoint_sha256"], self.pin)
        studio = composition(self.model, EXAMPLE)
        for stage in ("initial", "refined"):
            self.assertEqual(studio[stage]["proposal"]["checkpoint_sha256"], self.pin)
            self.assertEqual(studio[stage]["proposal"]["authority"], "none")
            ET.fromstring(studio[stage]["svg"])

    def test_relationships_and_transforms_are_validated(self):
        doc = self.model.infer(EXAMPLE)
        invalid = deepcopy(doc)
        invalid["relationships"][0]["target"] = "unknown"
        with self.assertRaises(ValueError):
            validate(invalid)
        element = doc["elements"][0]
        element["box"] = [.02, .02, .25, .25]
        element["rotation"] = 45
        element["scale"] = 1.2
        self.assertIn(element["id"], critique(doc, EXAMPLE)["checks"]["outside_margin"])


if __name__ == "__main__":
    unittest.main()
