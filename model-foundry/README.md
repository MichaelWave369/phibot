# PhiBot Model Foundry · Operation First Canvas

ΦDesigner 0.1.0 is a local, train-from-scratch design model. It takes a structured brief and returns an editable PhiDesign IR proposal. Python builds the corpus, trains both networks and hosts the CLI and Observatory. The optional Rust backend runs the trained networks natively from the same fingerprinted checkpoint.

[Run the other eight Foundry specialists](SPECIALISTS.md) for spatial plans, scores, circuits, timelines, meshes, code patches, study plans and schedules.

## Run First Canvas

From this directory, use Python 3.12 and install the pinned NumPy dependency. The training command creates an exclusive run directory. The downloadable bundle already contains the run under `runs/first-canvas`; choose a fresh path like `runs/replay` when retraining.

```sh
python -m pip install -r requirements.txt
python -m phidesigner.train --out runs/first-canvas
python -m phidesigner inspect
python -m phidesigner generate --brief examples/poster.json --output poster.json
python -m phidesigner critique poster.json --brief examples/poster.json
python -m phidesigner refine poster.json --brief examples/poster.json --output refined.json
python -m phidesigner render refined.json --output poster.svg
python -m phidesigner benchmark
python -m phidesigner serve
```

Open [the Observatory](http://127.0.0.1:8765) after starting it. Set canvas, objective, style constraints and seed, then compare Initial and Refined. Inspection and export follow the selected version. Browser exports contain plain editable IR or SVG. CLI generation and refinement write proposal envelopes, which the CLI can validate and unwrap. Inkscape on PATH enables `render ... --output poster.png`.

Train and inference can run offline after dependencies are installed. The run directory contains JSON parameters, with no pickle, dynamically loaded model code or remote service. `inspect` checks model identity and the checkpoint fingerprint. To verify against a digest obtained independently, put `--checkpoint-sha256 <digest>` before the subcommand.

### Rust inference

```sh
cargo build --locked --release --manifest-path native/Cargo.toml
python -m phidesigner --native native/target/release/phidesigner-native parity
python -m phidesigner --native native/target/release/phidesigner-native serve
```

On Windows append `.exe` to the Rust binary name. The direct Rust protocol takes `WEIGHTS SHA256 designer|critic` as command arguments and a rectangular JSON feature matrix via stdin. It verifies the bytes using the supplied pin and emits sigmoid outputs as JSON. The Python host drives structured intent handling, decoding, refinement and rendering over either backend.

### Reproduce and verify

```sh
python -m unittest discover -s tests -v
python -m phidesigner.train --config train-config.json --out runs/replay
python -m phidesigner --run runs/replay benchmark --output runs/replay/evaluation.json
python -m phidesigner.train --dataset-only --out runs/corpus.jsonl
python verify_evidence.py
# With the saved reference run, verify its weights and config too.
python verify_evidence.py --run runs/first-canvas
```

The reference CPU repeat reproduced the exact weights, provenance and evaluation bytes. For a different CPU, BLAS or NumPy build, compare evaluation results and native parity rather than assuming bit-identical floating-point training. The training receipt includes wall time, so its digest may differ even with identical weights. The evaluation receipt is bound to the weight digest and holdout brief digest.

## ΦDesigner model card

| Field | First Canvas |
| --- | --- |
| Architecture | Shared MLP for semantic slots, plus a small MLP critic |
| Parameters | 7,543 total, including both heads |
| Learned outputs | Normalized offsets and extents, canvas and ink color, shape accent color, relative typography size |
| Deterministic components | Role and anchor grammar, shape selection, accessibility rules, local refinement proposals, output validation and rendering |
| Intended use | Editable single-canvas layout studies, classroom experiments and visual workstation exploration |
| Evaluation | 180 unseen briefs from 90 held-out procedural families, compared with a fixed design grid and seeded random design factors |
| Scope | Limited procedural grammar, fixed sample copy, synthetic style labels and single-canvas artifacts |
| Authority | Every artifact is a proposal with `authority: "none"` |

Training and runtime details, supported IR fields and integration boundaries are in [First Canvas technical notes](DESIGN.md). Per-epoch curves, partition fingerprints, evaluation, parity, replay and browser results are under [evidence](evidence/ledger.json). Treat the ledger and hashes as local reproducibility records.

### Reference holdout results

| Metric | Fixed grid | Randomized | Learned initial | Learned refined |
| --- | ---: | ---: | ---: | ---: |
| Valid IR | 100% | 100% | 100% | 100% |
| Canvas margin compliance | 100% | 56.5% | 100% | 100% |
| Overlap-free canvases | 100% | 50.0% | 100% | 100% |
| Alignment checks satisfied | 100% | 21.2% | 90.5% | 90.7% |
| Spacing checks satisfied | 100% | 93.3% | 100% | 100% |
| Text meeting requested background contrast | 100% | 0% | 57.5% | 100% |
| Semantic role fulfillment | 100% | 100% | 100% | 100% |
| Title hierarchy | 23.1% | 41.3% | 87.5% | 87.5% |
| Estimated font fit | 85.7% | 44.8% | 83.6% | 83.6% |
| Intent adherence | 100% | 26.3% | 100% | 100% |
| Mean absolute error against teacher factors | 0.266622 | 0.332152 | 0.018355 | — |

The report averages per-brief rates and omits inapplicable checks. The baselines share the role grammar and renderer. The benchmark receipt also evaluates the fixed grid with the same refinement pass. Refinement changed 38.3% of learned drafts. Six seeds yielded six distinct outputs on each of nine objective briefs, with mean bounding-box standard deviation of 0.01545 normalized units. The critic ordered all synthetic clean/mutated pairs in the expected direction on this holdout. It sees rule-derived features, so this measures agreement with the procedural task. Human aesthetic quality, real-world language generalization and accessibility compliance require separate assessment.
