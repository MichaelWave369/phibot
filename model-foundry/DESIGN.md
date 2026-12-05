# First Canvas technical notes

## Architecture and independence

PhiBot providers serve the five-stage vessel loop and their adapter handles action proposals. The Foundry contract is a separate artifact boundary. `ArtifactModel.infer(intent)` accepts a versioned domain value and returns a versioned JSON artifact. `propose` snapshots the input, verifies the registered schemas and binds the input, artifact and checkpoint fingerprints to a proposal. The specialist implementation validates domain fields and emits its native artifact. Consumers must independently validate proposals before use. Any externally effective operation must go through its normal authorization path, including Reality Gate when applicable. Foundry training and inference have no references to the provider registry, bot manifests, tool executor, service controls, Learning Gate or production ledger.

| Design function | First Canvas implementation |
| --- | --- |
| Intent encoding | Objective and semantic role one-hots, log aspect ratio, constraints, palette phase, balance and seeded phase |
| Spatial encoding | Normalized slot bounds, row, column and number of peer slots |
| Composition | Shared 32→64→64→14 network with ReLU hidden layers and sigmoid output |
| Color | Learned RGB triplets for background, ink and accent, with deterministic contrast checks |
| Typography | Learned size with role-based font family and weight plus approximate fit |
| Visual grammar | Objective slot topology, grouping and declared ordering/alignment relationships |
| Decoder | PhiDesign IR with numeric geometry and restricted rendering primitives |
| Critic | 13→24→1 network trained to approximate a weighted rule score |
| Refinement | Up to two passes comparing the initial proposal to three bounded projections. Hard geometric and contrast regressions are refused, and the learned critic breaks deterministic score ties |

The CPU optimizer uses Adam on mini-batches with weighted MSE, separate seeded initializers/shuffles, validation-based checkpoint selection and fixed one-thread BLAS for the reference run. There were 45 design epochs (selected 44) and 30 critic epochs (selected 30). The design weighted validation MSE fell from 0.048952 to 0.000685. The critic validation MSE fell from 0.028741 to 0.001220. Reference training including data preparation and serialization took 2.777 seconds on CPU with Python 3.12.16 and NumPy 2.3.5.

## PhiDesign IR v1

An object with exactly `schema`, `canvas`, `constraints`, `elements`, `groups` and `relationships`. `phidesign.ir.v1` is the schema identifier. `canvas` has integer `width` and `height` in pixels and a six-digit RGB hex `background`. `constraints` has normalized `margin` and `gap` and a `text_contrast` ratio. Structural validity permits inspectable geometric violations, while the evaluator reports violations against these constraints.

| Field | Representation |
| --- | --- |
| Geometry | `box: [x,y,width,height]` in per-axis canvas fractions, `rotation` in degrees and uniform `scale` about box center |
| Element identity | Stable `id`, semantic `role`, integer `layer`, and `kind` |
| Shapes | `rect` with fractional `radius`, `ellipse`, or `path` with bounded local-coordinate `M/L/Q/C/Z` command arrays |
| Paint | RGB hex or a linear gradient with `from`, `to` and `angle` in degrees. Text uses solid paint |
| Typography | `text` and `typography` with `family`, pixel `size`, numeric `weight`, `align` and pixel `tracking` |
| Groups | `id` and ordered `members`, referencing element IDs |
| Relationships | `kind`, `source`, `target`, `tolerance`. Kinds are `align-left`, `align-top`, `above` and `before` |

The validator restricts each field, rejects dangling references and accepts up to 48 elements. SVG output has stable layer/ID ordering, local gradients, escaped text and no embedded code or external references. Layers and geometry are preserved in SVG, while semantic groups and constraints remain editable in the IR. Actual font availability may change SVG appearance, and rasterization varies with renderer and fonts. The critique uses conservative axis-aligned bounds around transformed shapes, an approximate font fit calculation and foreground-to-canvas contrast. Glyph-level clipping, text painted over other elements and subjective quality remain outside the evaluator’s scope.

A brief has exact fields as in [the example](examples/poster.json). `warmth` in the wire format is the continuous backdrop lightness control. The generator changes the responsive layout topology when width falls below height. The model learns continuous design factors inside the grammar. All nine objective families share the same parameters and decoder.

## Dataset card

The original procedural teacher produces layouts with continuous variations in framing, hierarchy, spacing, dimensions, color and alignment. It covers posters, abstract geometry, interfaces, dashboard cards, brands, invitations, editorials, responsive layouts and slides. Every family has two siblings with related constraints and styling. The partition namespaces and seed sequences separate families before generation. Objective types occur in every partition. The test establishes within-generator generalization to unseen families, with no assertion of generalization to an unseen objective or human design corpus.

| Partition | Families | Briefs |
| --- | ---: | ---: |
| Train | 540 | 1,080 |
| Validation | 90 | 180 |
| Test | 90 | 180 |

For each brief the corpus emits a procedural reference and one seeded, intentionally flawed version. Mutations cover overlaps, misalignment, contrast, hierarchy, high density and cramped spacing. A mutation without an applicable target falls back to overlap. This yields 2,880 annotated compositions across all splits. Design supervision is the teacher's normalized factor vector. Critic supervision is a continuous geometric/contrast score computed on the decoded compositions and their mutations. The test partition never enters optimizer updates or epoch selection. All samples come from repository MIT-licensed code and fixed local text. The receipt binds partition briefs and exact training/validation tensors by SHA-256. Raw corpus and checkpoint stay out of ordinary Git history.

## Foundry contract reservations

The artifact protocol uses `phibot.foundry.proposal.v1`. Specialized intent/artifact identifiers are reserved at the interoperability boundary. First Canvas implemented ΦDesigner. The [specialist follow-up](SPECIALISTS.md) implements the eight additional contracts.

| Specialist | Structured intent | Proposed domain artifact |
| --- | --- | --- |
| ΦDesigner | `phidesign.brief.v1` | `phidesign.ir.v1` |
| ΦArchitect | `phiarchitect.program.v1` | `phiarchitect.spatial-plan.v1` |
| ΦComposer | `phicomposer.brief.v1` | `phicomposer.score.v1` |
| ΦEngineer | `phiengineer.requirements.v1` | `phiengineer.design.v1` |
| ΦAnimator | `phianimator.brief.v1` | `phianimator.timeline.v1` |
| ΦSculptor | `phisculptor.brief.v1` | `phisculptor.mesh.v1` |
| ΦDeveloper | `phideveloper.spec.v1` | `phideveloper.patch.v1` |
| ΦScientist | `phiscientist.question.v1` | `phiscientist.study.v1` |
| ΦOrchestrator | `phiorchestrator.objective.v1` | `phiorchestrator.plan.v1` |

### Ecosystem handoffs (proposed v1 bindings)

| Project | Boundary |
| --- | --- |
| PhiOS | Launch the standalone runtime using a pinned `phibot.foundry.model.v1` manifest and separately controlled process permissions. |
| PixelForge | Import `phidesign.ir.v1` as editable layers, retaining source artifact hash in import metadata. |
| FramefieldStudio | Consume `phidesign.ir.v1` as a 2D scene reference with coordinates translated by the consuming adapter. |
| ParaCut | Import a rendered still or an editable `phidesign.ir.v1` layer package for motion work. |
| PhiSemantics | Map validated semantic fields to `phidesign.brief.v1` before inference. |
| Vibe | Bind a negotiated brief and resulting `phibot.foundry.proposal.v1` to its own review and consent record. |
| PhiVital369 | Consume model fingerprint, backend, latency and local evaluation receipt through an explicit observability adapter. |
| Agentora | Schedule proposal computation under host policy, and submit validated artifacts through its own authorization process where external action is requested. |

Next milestones are broader procedural grammar and user-editable copy, blinded human review on a separate corpus, and versioned import adapters selected one at a time. The research evidence covers the bounded model and the reported test corpus.
