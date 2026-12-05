# PhiBot Model Foundry specialists

The Foundry provides nine local research models. [First Canvas](README.md) covers ΦDesigner. The other eight each have their own intent schema, decoder, domain checker, trained checkpoint and evaluation receipt.

## Try the models

From the Foundry directory, install Python 3.12 and run `python -m pip install -r requirements.txt`. The downloadable bundle includes all nine trained checkpoints. From a Git checkout, train the eight specialists before using them.

```sh
python -m specialists.train all --out runs/foundry-second-wave
python -m specialists inspect all
python -m specialists infer architect --brief examples/specialists/architect.json --output plan.json
python -m specialists validate architect --brief examples/specialists/architect.json plan.json
python -m specialists export architect --brief examples/specialists/architect.json plan.json --output plan.svg
python -m specialists evaluate all
python -m specialists.demo --out runs/demo
```

Open `runs/demo/index.html` to see the generated examples. Put `--run PATH` before a command to select a different checkpoint directory. `infer` returns `phibot.foundry.proposal.v1` and `validate` verifies its input and artifact digests when passed an envelope. A plain domain artifact can also be checked against its intended brief. The checker distinguishes structural validity from quality metrics such as cut-off error or failed developer examples. CLI files are created exclusively.

For native inference, build the same Rust runtime used by First Canvas and run parity with the eight weights.

```sh
cargo build --locked --release --manifest-path native/Cargo.toml
python -m specialists --native native/target/release/phidesigner-native parity all
python -m specialists.demo --native native/target/release/phidesigner-native --out runs/native-demo
```

Use `.exe` on Windows. The binary accepts `WEIGHTS SHA256 HEAD` followed by a JSON feature matrix on stdin. Head names match the CLI names, and each new checkpoint declares its specialist. Python hosts intent validation, feature encoding, domain decoding and exports.

## Model cards

All eight use separate two-hidden-layer MLP checkpoints trained from scratch. The common modeling and fitting code leaves each specialist's input data, target factors and output representation independent. The mapped artifact is a proposal with zero external execution authority.

| Specialist | Learned behavior and output | Scope |
| --- | --- | --- |
| ΦArchitect | Room allocation and circulation width for a three-room studio. Editable spatial-plan JSON and SVG. | Abstract floor plan with an access topology. Building code, construction and accessibility require separate assessment. |
| ΦComposer | Scale degree, note length and velocity. Monophonic score JSON and MIDI. | Eight beats and one voice. Structured controls cover key, mode, tempo, energy, contour and swing. |
| ΦEngineer | Estimates resistance and capacitance for an ideal RC low-pass filter. Circuit JSON and SPICE netlist. | Educational small-signal response with E12 components. Actual loading and part tolerances require separate analysis. |
| ΦAnimator | Position, arc and squash factors for a two-point motion task. Keyframe JSON and animated SVG. | Seven keyframes for one 2D sprite. Interpolation and exact endpoints are deterministic. |
| ΦSculptor | Eight radial coefficients for a revolved form. Triangle-mesh JSON and OBJ. | Watertight lathed shapes with fixed topology and bounded ring geometry. |
| ΦDeveloper | Classifies an arithmetic rule from six input/output examples and emits the selected implementation. Patch JSON and unified diff. | One pure integer function from eight supported expressions. The checker recognizes and tests the limited expressions without executing supplied patch text. |
| ΦScientist | Proposes sample rate, observation count and repetitions for a synthetic damped signal. Study-plan JSON. | Budget allocation for a synthetic experiment. Measurements and evidence remain to be collected by the consumer. |
| ΦOrchestrator | Learns task priority from duration, precedence and critical-path features. Schedule JSON. | Five inert tasks and one to three workers. Decoder applies precedence and worker-occupancy constraints without dispatching jobs. |

Exact request fields are demonstrated in [specialist briefs](examples/specialists/). The artifact schemas are enforced by the checker in each corresponding module. Integration may consume the structured proposal and review metrics. External effects still follow the consuming runtime’s authorization path.

## Dataset and evaluation

The procedural corpora contain 1,152 train, 144 validation and 144 test briefs per specialist. Each partition uses a distinct RNG stream derived from the specialist ID and a shared versioned seed. Exact duplicate briefs are excluded across splits. Checkpoint selection used validation only. The archived runs contain the model manifests, training curves, provenance, and exact input and target tensor fingerprints for fitting. Synthetic teacher families and diagnostic developer operands can recur across partitions.

All 1,152 learned holdout artifacts met their structural contracts. The two comparisons use the same domain decoder with ridge-regression or seeded random factors. The scheduler also has a greedy critical-path comparison.

| Specialist | Primary metric, lower is better | Learned | Ridge | Random |
| --- | --- | ---: | ---: | ---: |
| ΦArchitect | Room-share MAE | 0.00491 | 0.01475 | 0.11346 |
| ΦComposer | Normalized melody-degree MAE | 0.02681 | 0.02622 | 0.25879 |
| ΦEngineer | Absolute log cut-off error | 0.08836 | 0.07429 | 2.51772 |
| ΦAnimator | Normalized position MAE | 0.00223 | 0.00140 | 0.10109 |
| ΦSculptor | Relative radius MAE | 0.00319 | 0.00184 | 0.31881 |
| ΦDeveloper | Spec failure rate | 0% | 20.1% | 85.4% |
| ΦScientist | Sampling policy MAE | 0.00682 | 0.01631 | 0.20781 |
| ΦOrchestrator | Makespan regret | 0.22% | 0.25% | 3.09% |

The scheduling reference exhaustively searches work-conserving priority orders for the five-task decoder. Critical-path dispatch had 0.54% mean regret in this comparison. The RC task met its 20% cut-off band on 90.3% of the learned holdout. ΦDeveloper passed all holdout examples and the separate fixed probes for the learned rules. These tests measure the documented synthetic tasks and bounded representations.

[Suite evidence](evidence/specialists-v0.1.0.json) records the checkpoint, dataset and evaluation digests, native parity and reproduction results. The ZIP contains the model bytes. The Git tree carries code, configuration, synthetic briefs and receipts.
