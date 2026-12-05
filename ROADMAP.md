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

Since 2026-10-11, sixteen green production releases have deployed exact `main`
commits to the public SysML v2 API, viewer, and Ask viewer. The latest recorded
green deploy is `6179b239` on 2026-11-30. Live production then deployed
`4894302a`, which the register footnote documents until the next green deploy.
The [baseline register](configuration-management/baseline-register.md#production-releases)
records each green deploy and is verified by `scripts/sync_baseline_register.py`.
A production release has no semantic-version tag, so it is not a versioned
release ([release terms](configuration-management/README.md#versioning-and-releases)).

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

Status snapshot on `main` (2026-12-05). Exact per-phase verdicts remain in the
model and `Method Check` runs.

| Increment | ASELCM layer | Outcome | Current state on `main` | Cross-increment dependencies | Next gate |
|---|---|---|---|---|---|
| `INC-AEBS-010` | System 1 + System 2 | Outcome 2 | AEBS read-only visualization on AAOS SDV guest; Phases 0–10 modeled and evidenced | Supplies AEBS reference visualization baseline for `INC-MW-011` and `INC-HMI-001` | Phase 11 baseline decision (deferred past `v0.1.0`) |
| `INC-MW-011` | System 1 + System 2 | Outcome 2 | Eclipse S-CORE middleware and SOME/IP gateway (`ADR 0023`, `ADR 0025`). Phases 0–11 baselined (`BL-MW-011-P12`). Open gaps: `GAP-MW-033`–`GAP-MW-048`. | Third governed member admitted with `ADR 0026`; supplies S-CORE gateway/relay path used by `INC-DRIVING-001`, `INC-DRIVING-002`, and `INC-HMI-001` | Bounded gap retirement in follow-up slices |
| `INC-DRIVING-001` | System 1 + System 2 | Outcome 2 | Closed-loop driving with AutoE2E. Phases 0–11 baselined (`BL-DRIVING-001-P11`, retained without evidence of record). Open gaps: `GAP-DRIVING-001`, `GAP-DRIVING-003`, `GAP-DRIVING-006`, `GAP-DRIVING-007`, `GAP-DRIVING-009`–`GAP-DRIVING-013`. | Consumes `INC-MW-011` S-CORE execution path; future software-to-node assignment depends on `INC-EE-001` compute nodes | Follow-up bench campaign if reopened in next wave |
| `INC-DRIVING-002` | System 1 + System 2 | Outcome 2 | Driver assistance with VisionPilot. Phases 0–11 baselined (`BL-DRIVING-002-P11`, session S1 bounded mixed verdicts). Open gap: `GAP-DRIVING-014`. | Shares S-CORE visualization recorder seam with `INC-DRIVING-001` and `INC-MW-011` | Target-runtime verification in follow-up slice |
| `INC-EE-001` | System 1 + System 2 | Outcome 2 | Vehicle E/E topology, compute nodes, and command routing. Phases 0–11 baselined (`BL-EE-001-P11`, `#605`) via `ee-s2-20261129` (`VC-EE-001`–`VC-EE-010` bounded pass). Carries 7 open gaps. | Supplies canonical `ComputeNode` declarations inside `#PhysicalEERealization` for `INC-EE-002` and software-to-node assignments (`ADR 0028`) | Timing/shaping follow-up in `INC-EE-002`; product-line admission in later slice |
| `INC-HMI-001` | System 1 + System 2 | Outcome 2 | Common HMI display across governed members (`ADR 0026`). Phases 0–10a and slice 10b scene core, AAOS IVI wrapper, HAR customization, and live Path B bridge merged (`#580`–`#585`, `#603`). Open gaps: `GAP-HMI-001`–`GAP-HMI-003`, `GAP-HMI-005`, `GAP-HMI-006`. | Depends on `INC-MW-011` IVI transport and `INC-EE-001` compute-node placement for future hardware assignment | Phase 10b target-runtime evidence and Phase 11 baseline (deferred past `v0.1.0`) |
| `INC-EE-002` | System 1 + System 2 | Outcome 2 | Zonal vehicle-network timing and traffic shaping. Phases 0–5 merged (`#607`, `#609`, `#611`, `#614`, `#615`, `#618`); Phase 6 draft open (`#625`). | Builds on `INC-EE-001` (`BL-EE-001-P11`) zonal topology and command-frame contract | Phase 6 review (`#625`); Phases 7–11 deferred past `v0.1.0` |
| `INC-ODD-001` | System 1 + System 2 | Outcome 2 | Highway ODD specification, ASAM OpenODD 1.0.0 projection, and runtime monitoring. Phases 0–4 merged (`#619`, `#621`–`#624`); Phase 5 draft open (`#626`). | Builds on `INC-DRIVING-002` (`BL-DRIVING-002-P11`), Eclipse S-CORE, and AAOS SDV notification | Phase 5 review (`#626`); Phases 6–11 deferred past `v0.1.0` |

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

### Gate status on 2026-12-05

Release candidate preparation for `v0.1.0` is active under
[`DEC-REL-001-v0.1.0-program-gate.md`](docs/acceptance-decisions/DEC-REL-001-v0.1.0-program-gate.md).
The Program Gate holds `Conditional Go`. Tag `v0.1.0` only after exact-SHA CI,
privileged ingestion, and production deploy pass on the candidate commit.

| Criterion | Status | Evidence |
|---|---|---|
| Checks, smoke tests, and the pytest suite pass from a clean checkout | Met (re-verified at candidate SHA) | CI `checks` passed on `main` across all 16 green production releases through `6179b239`. Re-verify on the `v0.1.0` candidate commit before tagging. |
| SysML v2 validation evidence is bound to the commit | Pending candidate-SHA run | Exact-SHA `Privileged Full-Model API Ingestion` and `Deploy Public SysML API` execute on the merged `v0.1.0` candidate commit before tagging. |
| Open P0/P1 milestone issues are resolved or deferred | Met | Milestone `v0.1.0` has 0 open issues and 11 closed issues (`#37` closed). |
| Pull requests are triaged; documents describe current practice | Met | PRs `#426`, `#279`, `#284`, `#517`, and `#399` closed. Kernel slimming (`#631`, `ADR 0028`) and prose clarity (`#616`–`#638`) merged. Active drafts `#625` and `#626` are tracked separately. |
| The baseline register identifies the release | Met (pre-tag) | Five baselines (`BL-MW-010-P12`, `BL-MW-011-P12`, `BL-DRIVING-001-P11`, `BL-DRIVING-002-P11`, `BL-EE-001-P11`) and 16 green deploys are recorded. `scripts/sync_baseline_register.py --check` passes. |
| Release notes separate demonstrated, experimental, and placeholder assets and limits | Met | Drafted and reviewed at [`configuration-management/releases/v0.1.0.md`](configuration-management/releases/v0.1.0.md). |
| No certification, homologation, or approval claim without evidence | Met | Pre-release wording audit re-run on 2026-12-05 across top-level, CM, compliance, continuous-homologation, getting-started, and deployment docs. Zero unsupported claims found. |
| Authorized Program Gate decision recorded | Met (Conditional Go) | Composite Program Owner and Chief SE decision recorded at [`docs/acceptance-decisions/DEC-REL-001-v0.1.0-program-gate.md`](docs/acceptance-decisions/DEC-REL-001-v0.1.0-program-gate.md). |

## Capability status

| Area | Status | Activation or next gate |
|---|---|---|
| SysML v2 method kernel, PLEML product-line model, viewer, Configurator, and API integration | Active | Keep model, implementation, validation, and publication evidence synchronized (`ADR 0022`, `ADR 0027`, `ADR 0028`). |
| Multi-increment SDV reference threads (AEBS, S-CORE middleware, closed-loop driving, driver assistance, E/E, HMI, ODD) | Active | `INC-MW-011`, `INC-DRIVING-001`, `INC-DRIVING-002`, and `INC-EE-001` baselined. Advance `INC-HMI-001`, `INC-AEBS-010`, `INC-EE-002`, and `INC-ODD-001` post-`v0.1.0`. |
| Governance, program–SE coordination, and release management | Active | Execute `v0.1.0` candidate ingest/deploy/tag under `DEC-REL-001`; adopt independent-review rules as reviewers join |
| Continuous homologation and compliance structure | Incubating | Add reviewed, bounded evidence cases without certification claims |
| DevSecOps security controls | Active | Close the Dependabot, code-scanning, and private-reporting gaps listed in `devsecops/devsecops-roadmap.md` |
| Digital continuity and digital twin | Incubating | Name a concrete decision, owner, data boundary, and verification case |
| Simulation interoperability | Dormant (directory-level) | Activate when an owned FMI/FMU/SSP increment and tool-compatibility assumptions exist; reviewed simulator execution already exists under AEBS and driving benches |
| Standards mapping | Dormant (directory-level) | Activate when a named mapping decision has an owner and review source; SHA-pinned UN R152 mapping exists as reviewed pilot work outside the directory |

Broad capability ambitions are not simultaneous delivery commitments. A
workstream moves to **active** only when it has an owner, a decision or issue,
a maintained artifact, and a verifiable next action.
