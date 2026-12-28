# Roadmap

This file names the current program outcomes, active increment wave, program
risks, and release gate. It is the low-churn governed program view; it does not
duplicate a ticket list.

- **Live execution status** (active tasks, pull-request triage, open questions)
  lives in GitHub pull requests, issues, milestones, and the project board.
- **Authoritative engineering state** lives in the SysML v2 model and
  revision-bound Semantic API. It covers increment charters, Phases 0–11
  readiness, open technical `GAP-*` records, and Phase 11 baseline dispositions.
- **Durable architecture and governance decisions** live in ADRs and
  [GOVERNANCE](GOVERNANCE.md#9-recording-decisions).
- **Authorized release and acceptance decisions** live under
  [`docs/acceptance-decisions/`](docs/acceptance-decisions/README.md).

## Foundation milestone

The original foundation milestone established the charter, repository
structure, contributor guide, and initial roadmap. Its four issues and the
milestone are closed as **Foundation setup — completed**. It is a historical
planning milestone, not a published release.

DE4SDV has not yet published a versioned release. The next release milestone is
`v0.1.0 — first reviewable engineering baseline`.

Since 2026-10-11, fifteen production releases have deployed an exact `main`
commit to the public SysML v2 API, viewer, and Ask viewer. The most recent
release deployed `65061b20` on 2026-11-25. The
[baseline register](configuration-management/baseline-register.md#production-releases)
records each one and is verified by `scripts/sync_baseline_register.py`. A
production release has no semantic-version tag, so it is not a versioned release
([release terms](configuration-management/README.md#versioning-and-releases)).

## Current outcome goals

### 1. Trustworthy change control

A contributor can identify and claim work, submit a focused pull request, and
obtain the appropriate independent review. The contributor can find the
resulting decision in the public project record. Administrator review bypasses
are exceptional and recorded rather than treated as the default workflow
([GOVERNANCE](GOVERNANCE.md#8-pull-request-review-and-merge-process)).

### 2. Coherent multi-increment SDV product-line thread

Governed product-line members (`ADR 0014`, `ADR 0023`, `ADR 0026`) are
traversable from operational context through needs, requirements, and
conceptual architecture. The thread continues through PLEML configuration
(`ADR 0022`, `ADR 0027`), physical/software realization, verification, and
bounded evidence without overclaiming compliance.

### 3. Reproducible public baseline

A clean checkout can run every public project-owned check. Licensed validation
is separately bound to the exact reviewed commit. Production deployments are
recorded automatically in the baseline register, and published viewer/API
outputs identify their source revision (`ADR 0012`, `ADR 0016`).

### 4. Contributor-usable project surface

Active, incubating, and dormant areas are explicit. Every active increment has
an owner, a reviewable artifact, visible cross-increment dependencies, and a
next gate. New contributors can complete the documented XS/S contribution path
without private project knowledge.

## Active increment wave and cross-increment dependencies

Status snapshot on `main` (2026-11-29). Exact per-phase verdicts remain in the
model and `Method Check` runs.

| Increment | ASELCM layer | Outcome | Current state on `main` | Cross-increment dependencies | Next gate |
|---|---|---|---|---|---|
| [AEBS visualization](textual-notation-of-model/packages/shared-assets/verification/aebs_visualization_assurance.sysml) | System 2 | Outcome 2 | Read-only AAOS bench. Retained observations do not verify an identified build. | Observes the configured member. It does not implement the common HMI display. | Check restoration and live degradation on an identified article. |
| `platform-software` | System 1 + System 2 | Outcome 2 | Living vehicle platform software, AAOS SDV and Eclipse S-CORE realizations (`BL-MW-010-P12`, `BL-MW-011-P12` consolidated under `packages/shared-assets/platform-software/` and `verification/`); open gaps carried explicitly (`GAP-MW-012`, `GAP-MW-025`–`GAP-MW-029`, `GAP-MW-033`–`GAP-MW-048`) | Third governed member admitted with `ADR 0026`; supplies S-CORE gateway/relay path used by AutoE2E, VisionPilot and the HMI display | Bounded gap retirement and compute-choice split |
| [AutoE2E closed-loop driving](docs/guides/closed-loop-driving-increment.md) | System 1 + System 2 | Outcome 2 | ADAS/AD owns the candidate. Verification owns the bench. `BL-DRIVING-001-P11` accepts no runtime result. Open gaps include `GAP-DRIVING-001`, `GAP-DRIVING-003`, `GAP-DRIVING-006`, `GAP-DRIVING-007` and `GAP-DRIVING-009`–`GAP-DRIVING-013`. | Uses the S-CORE path in `platform-software`. The reference configuration is not a planned member. | Resolve the bench gaps before claiming a run. |
| [VisionPilot driver assistance](docs/guides/driver-assistance-increment.md) | System 1 + System 2 | Outcome 2 | `BL-DRIVING-002-P11` covers the modified build in simulation session S1 only. `GAP-DRIVING-014` remains open. | Shares the S-CORE observation path with AutoE2E. The candidate does not provide the independent emergency path. | Verify the target build separately. |
| `ee-vehicle-network` | System 1 + System 2 | Outcome 2 | Living zonal E/E vehicle network (`BL-EE-001-P11`, `BL-EE-002-P11` consolidated under `packages/shared-assets/ee-vehicle-network/` and `verification/`) | Supplies canonical `ComputeNode` declarations inside `#PhysicalEERealization` for software-to-node assignments | Product-line admission and closed-loop follow-ups |
| [HMI display](docs/guides/hmi-display-increment.md) | System 1 + System 2 | Outcome 2 | Common capability (`ADR 0026`), not a member realization. Scene drawing, scene contract, AAOS IVI wrapper and HAR customization merged (`#580`, `#582`, `#583`, `#585`). Ten planned cases, no case results. | `HMI-CONFIG-001` keeps the selected platform stack. Hardware assignment remains open. | Resolve eleven pending display questions and the bench limits. `GAP-HMI-001`–`GAP-HMI-003`, `GAP-HMI-005` and `GAP-HMI-006` remain open. |

## Program risk register

Reviewed at least every two months and at each release gate
([GOVERNANCE](GOVERNANCE.md#10-program-and-systems-engineering-coordination)).
Technical product gaps stay in the SysML model (`IncrementGap`) and are linked
here when they create program-level exposure.

| Risk | Description | Owner | Trigger | Mitigation | Related model/ADR refs |
|---|---|---|---|---|---|
| `R1` | Single-maintainer review bottleneck keeps exceptional administrator merges active | Program Owner | Open PRs waiting >14 days without independent review, or bypass pressure on non-trivial scope | Promote independent reviewers per `GOVERNANCE.md` §5; keep bypasses strictly bounded and logged | `GOVERNANCE.md` §8 |
| `R2` | Manual operational registers drift behind live deployments (9 deploys missed between 2026-10-28 and 2026-11-25) | Program Owner | Live `/deployment-status.json` commit absent from `baseline-register.md` | Run `scripts/sync_baseline_register.py --write` after every deploy and enforce `--check` at release gates | `ADR 0016`, `ADR 0017` |
| `R3` | Long-lived stale draft/open PRs create merge drag and obscure active scope | Program Owner + Chief SE | Any PR inactive >30 days without an explicit keep/split/close disposition | Triage open PRs monthly; close superseded drafts cleanly (as done for PR #426) | `GOVERNANCE.md` §10 |
| `R4` | Upstream toolchain and reference-stack churn (SysIDE CLI, Sysand index availability, S-CORE, AutoE2E, VisionPilot) | Chief SE | CI `sysand sync` outage or upstream incompatibility on pinned refs | Pin exact lockfiles and commits in `UPSTREAM.md`; run realization-readiness probes before bench campaigns | `GAP-MW-036`, `GAP-MW-041`, `GAP-DRIVING-001` |
| `R5` | `v0.1.0` scope creeps across parallel increments without cutting a bounded versioned baseline | Program Owner + Chief SE | New increments open while `v0.1.0` has no candidate SHA or acceptance record | Freeze a concrete `v0.1.0` candidate SHA, run the Program Gate + SETR review, and commit the decision record under `docs/acceptance-decisions/` | `ADR 0014`, `ADR 0023`, `ADR 0026` |

## v0.1.0 release gate

The release candidate must satisfy all of the following at one exact commit:

- repository checks, smoke tests, and the complete project-owned pytest suite
  pass from a clean checkout;
- required SysML v2 validation evidence is bound to the candidate commit;
- open P0/P1 milestone issues are resolved or explicitly deferred with a
  recorded reason;
- active pull requests are triaged and the roadmap and contributor/governance
  documents describe current practice;
- the baseline register identifies the model, implementation assets,
  dependencies, validation evidence, and source commit (with production-release
  parity verified by `scripts/sync_baseline_register.py --check`);
- release notes distinguish demonstrated assets, experimental assets,
  placeholders, and known limitations;
- no artifact claims certification, homologation, or regulatory approval that
  the evidence does not establish; and
- an explicit Program Gate decision record is committed under
  [`docs/acceptance-decisions/`](docs/acceptance-decisions/README.md).

### Gate status on 2026-11-29

No `v0.1.0` candidate commit is frozen yet. The table shows what the current
baseline and production releases already satisfy.

| Criterion | Status | Evidence |
|---|---|---|
| Checks, smoke tests, and the pytest suite pass from a clean checkout | Met at each production release | CI `checks` passed on `main` across all 15 production releases through `65061b20` |
| SysML v2 validation evidence is bound to the commit | Met at each production release | Exact-SHA privileged ingestion run bound to each production release in `baseline-register.md` |
| Open P0/P1 milestone issues are resolved or deferred | Met | Milestone `v0.1.0` has one open issue (#37, onboarding docs, no P0/P1 label) |
| Pull requests are triaged; documents describe current practice | Partly met | PR #426 withdrawn; `GOVERNANCE.md`, `ROADMAP.md`, and `baseline-register.md` synced on 2026-11-29. Stale open PRs (#279, #284, #399, #517) still need explicit disposition |
| The baseline register identifies the release | Partly met | All 15 production releases through `65061b20` are recorded; no `v0.1.0` row exists yet |
| Release notes separate demonstrated, experimental, and placeholder assets and limits | Not met | No `v0.1.0` release notes drafted yet |
| No certification, homologation, or approval claim without evidence | Not checked | Pre-release wording audit for the `v0.1.0` candidate SHA has not run yet |
| Authorized Program Gate decision recorded | Not met | `docs/acceptance-decisions/` currently holds zero decision records |

## Capability status

| Area | Status | Activation or next gate |
|---|---|---|
| SysML v2 method kernel, PLEML product-line model, viewer, Configurator, and API integration | Active | Keep model, implementation, validation, and publication evidence synchronized (`ADR 0022`, `ADR 0027`) |
| Multi-increment SDV reference threads (AEBS, S-CORE middleware, closed-loop driving, driver assistance, E/E, HMI) | Active | Complete living shared-asset consolidation (`ADR 0029`, `ADR 0030`) and HMI target verification; carry open gaps explicitly |
| Governance, program–SE coordination, and release management | Active | Triage stale PRs, adopt independent-review rules, and close the `v0.1.0` Program Gate |
| Continuous homologation and compliance structure | Incubating | Add reviewed, bounded evidence cases without certification claims |
| DevSecOps security controls | Active | Close the Dependabot, code-scanning, and private-reporting gaps listed in `devsecops/devsecops-roadmap.md` |
| Digital continuity and digital twin | Incubating | Name a concrete decision, owner, data boundary, and verification case |
| Simulation interoperability | Dormant (directory-level) | Activate when an owned FMI/FMU/SSP increment and tool-compatibility assumptions exist; reviewed simulator execution already exists under AEBS and driving benches |
| Standards mapping | Dormant (directory-level) | Activate when a named mapping decision has an owner and review source; SHA-pinned UN R152 mapping exists as reviewed pilot work outside the directory |

Broad capability ambitions are not simultaneous delivery commitments. A
workstream moves to **active** only when it has an owner, a decision or issue,
a maintained artifact, and a verifiable next action.
