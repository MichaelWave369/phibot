# PhiBot

**PhiBot** is a governed micro-agent runtime and local agent-service layer inspired by Vessie / PhiVessel.

The Rung 0-7 architecture is complete. Current work is target-machine field qualification.

## PhiBot Model Foundry

[Operation First Canvas](model-foundry/README.md) introduces ΦDesigner, a standalone, locally trained model for structured design briefs and editable design proposals. The [Foundry specialist suite](model-foundry/SPECIALISTS.md) adds eight independently trained local models for other domains.

## PHIBOT-43: Exact-commit GitHub CI evidence, never merge permission

The new operator command `npm run crew:ci:read -- --draft <uuid> --repo . --remote MichaelWave369/phibot` **re-verifies the PHIBOT-42 local commit**, then uses GitHub read-only calls to confirm the allowlisted remote branch still points to the **exact same SHA**. It inspects the latest matching GitHub Actions `CI` workflow and `test` job, distinguishes pass/fail/pending/missing evidence, and saves a local, self-hashed observation receipt. `crew:ci:list` displays prior receipts. **No push, PR, CI trigger, merge, deploy or new grant** is performed. PhiBot's current CI runs on `main` pushes or pull requests, so a documentation-branch push alone may not produce CI. See [PHIBOT-43 operator guide](docs/CREW_REMOTE_CI_EVIDENCE.md).

## PHIBOT-42: Human-gated local Git commit, no remote action

A PHIBOT-41 verified Markdown working-tree edit can now be staged and **committed locally** with a **new one-use Reality Gate grant** through the separate interactive `crew:commit` CLI. It only operates on an explicit `phibot/docs-...` branch, refuses unrelated or staged content, validates the exact approved file hash, commits precisely one path, and updates the local branch using compare-and-swap. `crew:commit:verify` independently checks the parent/commit/tree/blob and filesystem SHA-256. This capability is **not registered for bots or servers**, and **does not push, open a PR, run GitHub CI, deploy, or merge**. See [PHIBOT-42 operator guide](docs/CREW_LOCAL_DOC_COMMIT.md).

## PHIBOT-41: Explicit Reality Gate for one local Markdown edit

An operator can now take a **previously human-reviewed and checksum-recorded PHIBOT-40 Markdown draft** and, in an interactive local terminal only, authorize one exact **working-tree replacement** through PhiBot's existing one-use Reality Gate. The capability is registered only for this CLI, never as a normal bot tool or server endpoint. The target repository, commit, file, diff and before/after SHA-256 are revalidated; the operator must type `APPLY <Reality-Gate-digest-prefix>`. `crew:apply:verify` independently checks the actual bytes and uncommitted Git state. **No git add/commit/push, PR, merge, CI success, model inference or deploy** results from this operation. See [PHIBOT-41 local operator guide](docs/CREW_MARKDOWN_APPLY.md).

## PHIBOT-40: Exact Markdown draft, no write authority

A human can turn an acknowledged PHIBOT-39 crew handoff into a **precise Markdown replacement proposal**. The local `crew:draft:preview` command reads an operator-edited candidate from ignored `.phibot/crew-drafts/`, rechecks the reviewed Git commit and target hash, and shows a bounded diff. A separate interactive `crew:draft:record` action requires a typed digest and stores one tamper-evident, inert proposal per handoff. **No repository file is edited, and the existing Reality Gate source-repair tool does not accept this Markdown packet.** A future, separate human-gated path is required before any actual write. See [PHIBOT-40 operator guide](docs/CREW_MARKDOWN_DRAFT.md).

## PHIBOT-39: Human-reviewed, source-pinned local advisory handoff

After a complete PHIBOT-38 review, operators can preview an exact, source-hashed Scout/Patch/Skeptic proposal with `npm run crew:handoff:preview -- --review <uuid> --repo .`. A separate interactive `crew:handoff:review` action requires a typed SHA-256 digest prefix and stores one immutable local human-reviewed advisory packet per source review. Source blob/hash, current HEAD and target clean-state are rechecked; no executable patch, code write, GitHub call or Reality Gate grant is created. See [PHIBOT-39 field guide](docs/CREW_REVIEW_HANDOFF.md).

## PHIBOT-38: Read-only source-pinned crew review

An explicit local `crew:pinned` command lets Scout, Patch and Skeptic inspect one allowlisted Markdown file from an exact local Git commit SHA, with blob and SHA-256 evidence. It requires a recent matching local model-readiness receipt and uses three separate bounded advisory Ollama calls. No role gets tool permissions, repository write access, model-changing authority or permission to merge. Outputs are **unverified human-review suggestions**, not proof or approved repairs. See [the PHIBOT-38 operator guide](docs/CREW_PINNED_REVIEW.md).

## PHIBOT-17 R2: opt-in PocketBrain Tiny browser qualification lab

The old unmergeable PR #23 is being replaced with a self-contained, review-only browser lab: two serial Scout/Skeptic advisory sessions on one explicitly loaded local Tiny model and a completely synthetic market fixture. First-party SDK source is vendored in this repository; external model/runtime downloads require a separate human click and are not yet content-attested. No trades, real prices, GitHub writes, bot spawning or auto-merge. On successful GitHub Pages deployment, try [/phibot/market-lab/](https://michaelwave369.github.io/phibot/market-lab/) without a local installation. See [the R2 review and acceptance guide](docs/POCKETBRAIN_BROWSER_HOST_R2.md). The public Mission Control remains a separate simulation.

## PHIBOT-16: PocketBrain Tiny market scout (experimental)

A read-only, governed market-research seam now validates caller-supplied timestamped prices against explicit host and freshness policies, records source-claimed (not independently verified) evidence receipts, and supports isolated PhiBot advisory sessions over one injected PocketBrain Tiny browser client. No live feed, browser host, background schedule, model download, financial transaction, or production cross-runtime connection is bundled. PocketBrain Tiny remains a browser-only SDK candidate; the Node bridge and live real-model qualification are future gates. See [PHIBOT-16](docs/POCKETBRAIN_MARKET_CREW.md).

## Field qualification

```bash
npm run qualify:doctor
npm run qualify
```

The doctor now runs a representative PhiBot provider request rather than a toy probe.

Governed Ollama stages use:

- thinking disabled
- JSON Schema structured output
- bounded generation
- warm model retention
- one narrowly scoped retry for Ollama's token-repeat abort

Every other provider failure remains fail-closed.

See [docs/FIELD_QUALIFICATION.md](docs/FIELD_QUALIFICATION.md), [docs/ACCEPTANCE.md](docs/ACCEPTANCE.md), and [docs/ROADMAP.md](docs/ROADMAP.md).

## PHIBOT-08: CloudWorker Scout evidence (review-only)

PhiBot can now inspect an externally supplied fixed Scout observation receipt generated by FieldCloudWorker. This **does not** run, register, or authorize a PhiBot remotely. The adapter validates source-byte consistency, time/expiry, identity reference and zero-authority limits, returning a redacted review projection. See [PHIBOT-08](docs/CLOUD_MISSION_EVIDENCE.md).

## PHIBOT-09: Read the live cloud Scout evidence

Run `npm run cloud:inspect` to perform one explicit, bounded, unauthenticated GitHub read of FieldCloudWorker's public Scout mission and parent status at one commit, then correlate the referenced GitHub Actions run. The returned record stays **unverified public evidence** and has no model, spawn, write, memory or routing authority. This is **not** a hosted PhiBot. See [PHIBOT-09](docs/CLOUD_PUBLIC_ACQUISITION.md).

## PHIBOT-10: Manual cloud-read field qualification

A new **manual-only** GitHub Actions workflow will run PHIBOT-09 against the real public CloudWorker receipts, then validate the redacted output with an explicit no-authority schema. It is **not** a PhiBot model/runtime field qualification. See [PHIBOT-10](docs/CLOUD_FIELD_QUALIFICATION.md). Offline negative controls also run in normal CI.

## PHIBOT-11: operator-only local Scout shadow reasoning

`npm run scout:shadow -- --ack-unverified-public` explicitly retrieves the live public Scout evidence, verifies a fresh result, and runs **one local Ollama reasoning stage** inside the existing PhiBotRuntime. It has zero tools, memory admission, granted permissions, remote inference, or persistent bot spawning. See [PHIBOT-11](docs/LOCAL_SCOUT_SHADOW.md). No background agents are installed.

## PHIBOT-12: real local Scout acceptance receipts

After the manual cloud-public qualification, run `npm run scout:field -- --ack-unverified-public --model qwen3:4b` on a Windows/Node 22/Ollama machine. A successful one-shot public read and bounded local reasoning stage saves **only sanitized pass metadata and a hash** in `.phibot/scout-qualification/`. No model text, tool grants, background bots or memory content are persisted. See [PHIBOT-12](docs/SCOUT_LOCAL_FIELD_RECEIPT.md).

## PHIBOT-13: Explain local field refusals safely

`scout:field` now labels a failed operator run by phase (PUBLIC_READ, LOCAL_OLLAMA, QUALIFICATION, LOCAL_SAVE, ARGUMENTS) and prints fixed no-payload diagnostic codes rather than a generic refusal. It never prints raw model text or GitHub data. [Windows diagnostics](docs/SCOUT_FIELD_DIAGNOSTICS.md).

## PHIBOT-14: Action-free Scout advisory schema

When `scout:field` or `scout:shadow` is invoked, local Ollama receives an **advisory-only** output schema permitting only `summary` and `confidence`. The Shadow interpreter independently rejects any `action` key (including `action:null`) or extra field. This addresses the first real Windows `PHIBOT_SHADOW_MODEL_PROPOSED_ACTION` refusal without weakening authorization boundaries or changing normal PhiBot provider behavior. See [PHIBOT-14](docs/SCOUT_ADVISORY_ONLY.md).

## PHIBOT-15: Read-only Scout receipt handoff

After the first real local Scout PASS, `npm run scout:handoff -- --receipt .phibot/scout-qualification/scout-XXXXX --ack-local-self-report` validates the local hashed qualification record and prints a **redacted advisory handoff** for operator copying. No model, network call, permission, memory admission, or Vessie connection occurs. See [PHIBOT-15](docs/SCOUT_RECEIPT_HANDOFF.md).

## Repo Steward (candidate, opt-in)

The standalone Repo Steward can survey owned public GitHub repositories for open issues and README/roadmap checkboxes. After explicit per-repository allowlisting and local credential setup, it can ask a loopback Ollama model for **one** bounded, single-file edit and open a **draft PR** for an issue labeled `phibot-ready`. It never merges, deploys, runs target-repository commands or treats a roadmap checkbox as write authorization. This is **not yet integrated** with the main Reality Gate and needs field qualification.

Run `npm run steward:scan` for a read-only inventory. See [Repo Steward setup, controls and limitations](docs/REPO_STEWARD.md) before using `steward:dry` or `steward:run`.

### PHIBOT-19: Repo Steward queue and CI verifier

Repo Steward can now skip already-attempted issue branches and move to the next eligible issue. The separate `npm run steward:verify` command checks SHA-bound GitHub Actions/check-status evidence for explicitly authorized draft PRs, including missing/failed/pending checks and stale branches. It is **read-only**, does not run tests locally, does **not** auto-merge or promote, and is not scheduled by default. See [the setup and qualifications](docs/REPO_STEWARD.md).

### PHIBOT-20: PatchBot + SkepticBot CI repair (candidate)

`npm run steward:repair:dry` can inspect an explicitly authorized PhiBot draft PR with **failed GitHub CI**, ask a local PatchBot model for a bounded repair, and have a different local SkepticBot review it. Only an explicitly enabled `steward:repair` can commit **one** repair attempt to the existing draft PR branch. It neither runs repo code nor merges, deploys or promotes any PR; the next CI run is unverified until re-inspected. This is an **isolated opt-in candidate** outside PhiBot's main Reality Gate; no background schedule is installed. See [PHIBOT-20 field and threat model](docs/CI_REPAIR_SKEPTIC.md).

### PHIBOT-21: governed GitHub RepoScout reads

Two **read-only** GitHub capabilities, `repo.steward.discover` and `repo.steward.inspect`, are now registered in PhiBot's normal `ToolExecutor` registry with registry-owned `read` authority, manifest checks, explicit repository allowlisting, fail-closed validation and ledger receipts. See [governed RepoScout setup](docs/GOVERNED_REPO_SCOUT.md) and the least-authority example manifest `bots/examples/repo-scout.phibot.json`. The existing Repo Steward draft/repair scripts are **not** brought under the Reality Gate by this rung. No background job or GitHub write is enabled.

### PHIBOT-22: exact Reality-Gated documentation draft writes

`repo.steward.draft` is a real registered `write` tool that **always** requires a signed, single-use Reality Gate grant bound to the entire proposal, even if a bot manifest says `write: true`. Its first scope is only one approved existing README/docs Markdown file on an allowlisted repo, committed to one new `phibot/issue-N` branch and opened as an unverified **draft PR**. No code edits, merging, deployment, or scheduling. The interactive `npm run steward:governed-draft -- <proposal.json>` requires operator confirmation of the exact digest and local opt-in environment settings. See [governed write guide](docs/GOVERNED_DRAFT_GATE.md).

### PHIBOT-23: human-approved governed source-code repair

`repo.steward.repair` is a **mandatory Reality-Gated** write capability for one exact replacement in an existing, still-authorized **draft PR** with verified failed CI on its pinned head SHA. Source edits are limited to permitted `src/` or `test/` files; earlier repairs, multiple-file PRs, stale heads, revoked issues, missing/pending checks and unallowlisted repositories are rejected. A real write requires a human to review the complete proposal and type the approval digest via `npm run steward:governed-repair -- <proposal.json>`. Its one commit remains **CI unverified** until new checks complete. No unattended scheduling or auto-merge is enabled. See [the governed repair field protocol](docs/GOVERNED_REPAIR_GATE.md).

### PHIBOT-24: PatchBot/SkepticBot to governed repair handoffs

`npm run steward:repair:handoff` now uses the existing dual local Ollama model prototype **only to propose and independently review** a bounded repair for an authorized failing draft PR. It saves an immutable local JSON proposal under ignored `.phibot/repo-steward/handoffs/`; `npm run steward:handoffs` lists pending local proposals and checks their shape without reading GitHub. An operator must still inspect the file and explicitly approve the exact replacement through `steward:governed-repair`. **The old `steward:repair` direct-write route is now disabled.** No automatic PR merge, repair approval or scheduling. See [the handoff workflow and Windows setup](docs/REPAIR_HANDOFF_QUEUE.md).

### PHIBOT-25: bounded read-only work queue

`npm run queue:enqueue -- <capability> '<JSON>'` accepts only the governed GitHub **read** tools `repo.steward.discover` and `repo.steward.inspect`, with an explicit owner-scoped repository allowlist. `npm run queue:run-once` invokes the existing PhiBot ToolExecutor under a read-only manifest, processes at most two attempts per invocation by default, and stores local job/lease/event evidence under ignored `.phibot/work-queue/`. `npm run queue:list` shows metadata and observation status without raw GitHub content. There are no installed timers, autonomous grants, model calls, GitHub writes, merges or deployments. See [bounded queue operations and recovery](docs/BOUNDED_WORK_QUEUE.md).


### PHIBOT-26: local operations dashboard

Run `npm run queue:dashboard` for an original, dependency-free, **localhost-only** interface showing persisted RepoScout queue jobs, budgets, lease/deadline information, worker lock, recent receipt transitions and read-only observation results. The dashboard starts **view-only**. To enable *manual* enqueue and one bounded read pass, explicitly start it with `PHIBOT_QUEUE_DASHBOARD_ACTIONS=1`. It uses only the existing read-only ToolExecutor manifest and queue worker. No schedule, model inference, branch creation, Reality Gate grant issuing, GitHub write, merge or deployment is introduced. See [Windows setup and local security model](docs/LOCAL_QUEUE_DASHBOARD.md).


### PhiBot Mission Control: public React Pages showcase

An original React/Vite version of the Mission Control dashboard lives in [`site/`](site/), with GitHub Pages deployment through [`pages.yml`](.github/workflows/pages.yml). It is a **public interactive simulation** with illustrative repository jobs, sample receipts, demo queue controls, and a governance walkthrough. **It cannot access the local work queue, credentials, Reality Gate, Ollama, or GitHub write APIs.** The real Node operator dashboard remains private to `127.0.0.1`.

Intended public URL after merging, enabling **Settings → Pages → Source: GitHub Actions** if needed, and verifying successful deployment: **https://michaelwave369.github.io/phibot/**. See [public showcase deployment and safety guide](docs/PUBLIC_MISSION_CONTROL.md).


### PHIBOT-27: live local crew observer

The existing localhost operations dashboard now has an opt-in, read-only **Live Crew** panel connected to an explicitly started PhiBot service. Set `PHIBOT_CREW_SERVICE_PORT` to the separately started service's loopback port to display real registered bots, service-reported run states, configured model names, and sanitized current-process events. It never fabricates live bots, runs tools, changes models, delegates work, or grants permissions. The display is a local service self-report, **not independently attested**. See [the local crew guide](docs/LIVE_CREW_OBSERVER.md).


### PHIBOT-28: operator-only local queue qualification

After completing a real read-only job through the local Mission Control, run `npm run queue:qualify` in the same PhiBot clone and with the same `PHIBOT_REPO_ALLOWLIST`. It validates a completed job and its durable `ENQUEUED → LEASED → OBSERVED` transitions, checks evidence agreement, and saves one non-overwritable metadata-only SHA-256 self-report under ignored `.phibot/work-queue/qualification/`. If multiple jobs are complete, specify `-- create --job <64hex>`. A separate `verify --job <64hex>` checks the receipt's self-hash. This is **local consistency evidence, not independent remote attestation**. No network traffic, GitHub writes, model calls, or schedule is introduced. See [PHIBOT-28 Windows qualification guide](docs/LOCAL_QUEUE_FIELD_QUALIFICATION.md).


### PHIBOT-29: read-only CI Inspector eligibility preflight

`npm run queue:inspect:preflight -- --repo <allowlisted-owner/repo> --pr <number> --checks <exact-check-names>` first inspects a **real open, authorized PhiBot draft PR** and the live SHA-bound CI contexts using GitHub **GET** requests only. It rejects normal/merged PRs, revoked `phibot-ready` issues, stale branches, missing checks or moving PR heads before consuming a queue attempt. Only an explicit `--enqueue` locally records a bounded `repo.steward.inspect` job; the worker will independently recheck it when run. No GitHub writes, models, background schedule, or Reality Gate grants are added. See [CI Inspector preflight and field qualification guide](docs/CI_INSPECTOR_PREFLIGHT.md). A real eligible draft remains necessary for the field trial.

### PHIBOT-30: Learning Gate R1 failure capsules and advisory replay

Learning Gate R1 adds an operator-triggered, **local-only** failure-observation protocol: immutable metadata-only capsules, deterministic recurrence signatures, review-only lesson proposals requiring at least two distinct *caller-claimed* run IDs, and a simulated replay of the sole `STOP_RETRY_ADVISORY` effect. Run `npm run learning:list` or see [the Learning Gate R1 guide](docs/LEARNING_GATE_R1.md). Nothing is hooked to the main queue yet; no live retry enforcement, independent source attestation, automatic policy promotion, GitHub write, model execution, or merge is authorized. The new negative-control tests run in `npm test`.

### PHIBOT-31: Learning Gate R2 live CI read bridge

The operator-invoked `npm run learning:ci` command can preview (default) or explicitly locally capture one **GitHub-read, SHA-pinned, failed CI check** on a still-authorized PhiBot draft PR. It rechecks PR identity and failed check evidence, requires a scoped repository allowlist, and makes **GitHub GET requests only**. Local capture produces the same **R1 LOCAL_SELF_REPORT** capsule class, not a trusted/attested policy authority. No queue automation, CI retry, write grant, merge, policy promotion, or automatic enforcement. See [R2 CI bridge guide](docs/LEARNING_GATE_R2_CI_BRIDGE.md).

### PHIBOT-32: Learning Gate R3 same-provider CI corroboration and human review

R3 adds a separate check-run detail verification pass after R2's SHA-bound CI preflight. `npm run learning:review:verify -- ...` previews an unsigned, metadata-only audit by default; `--save` explicitly records a local immutable audit. Two recent audits for distinct failing commit SHAs and check-run IDs may produce a **human-review-only** packet via `npm run learning:review:propose -- <audit-id-1> <audit-id-2>`. **Both verification paths use GitHub; this is not independent cryptographic attestation.** No automatic policy promotion, grants, merges, CI retries, or queue integration. See [R3 review guide](docs/LEARNING_GATE_R3_REVIEW.md).

### PHIBOT-36: local crew model readiness evidence

The manually invoked `npm run model:qualify -- --model qwen3:4b` command now exercises the **existing representative governed Ollama provider doctor**, requires an **exact echoed model identity**, and saves an immutable PASS/FAIL self-report under ignored local state. `npm run model:status` and the localhost Crew dashboard show recent, failed and stale results separately. This does **not** run missions, grant permissions, prove model quality, or qualify the actual Windows machine from CI. See [crew readiness field guide](docs/CREW_READINESS.md).


### PHIBOT-35: explicitly approved live-service model configuration

A new **terminal-only** `npm run model:apply` command can change the configured model of one idle PhiBot under exact SHA-256 digest confirmation. It connects to the existing local PhiBot service, which must explicitly enable a separate authenticated model-control endpoint and independently check that the target Ollama model tag is currently reported. A registry compare-and-swap protects the exact bot revision. **Only manifest.model changes**; no inference, mission execution, bot spawning, Reality Gate grants, GitHub writes, or authority/capability changes occur. Model selection persists in the service registry across ordinary service restarts; replacing existing manifests requires a separate explicit startup flag. See [PHIBOT-35 operator safety guide](docs/GOVERNED_MODEL_SWITCH.md). Windows/Ollama field qualification remains outstanding.


### PHIBOT-34: live crew model and mission planning (review only)

The localhost Crew Observer now shows installed Ollama tags from an explicitly configured local port and lets an operator select a candidate model and mission label for an idle registered bot. With a separate manual planning opt-in, the server builds and rechecks an exact SHA-256 proposal bound to the bot's current model and revision. This is **review only**: no model is switched, no mission is dispatched, no tool or model inference runs, no permission grant is issued and no GitHub write occurs. See [PHIBOT-34 Windows operator guide](docs/CREW_MODEL_PLANNER.md). Model tags are self-reported by Ollama, not verified inference capabilities.


### PHIBOT-33: Learning Gate R4 simulated regressions and offline PhiOS review request

R4 evaluates a fresh, unsigned PHIBOT-32 review proposal against eight fixed synthetic counterfactual cases (three expected matches and five near-miss exclusions), reporting **synthetic** false-positive and false-negative rates. It refuses missing, stale, altered, or unqualified input. Run `npm run learning:regression:evaluate -- <r3-proposal-id> fixtures/learning-r4-regression.v1.json` for a no-write preview. An explicit `learning:regression:handoff` produces only an immutable **local, untrusted, non-executable** request for a *future* PhiOS Reality Gate review intake. This does **not** implement a PhiOS consumer, cross-project integration, independent real-world testing, a signed grant, or an automatic policy change. See [the R4 contract and safety limits](docs/LEARNING_GATE_R4_REGRESSION.md).
