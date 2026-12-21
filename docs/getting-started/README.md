# Getting started with DE4SDV

DE4SDV (Digital Engineering for Software-Defined Vehicle) is an open-source
project for systems engineering of software-defined vehicles (SDVs). It
develops reference assets for SysML v2 models, product-line engineering,
digital continuity, simulation interoperability, and continuous compliance
work. It is also a workstream within the INCOSE Automotive Working Group.

**Start with [DE4SDV through one case study](case-study.md)** for a
plain-language tour. It covers the configurable SDV stack and product line,
and the emergency-braking capability that exercises it. It also explains how
agents, a deterministic Method Check, and people share the work, plus CI/CD
and bounded contribution tasks. No tools or modeling background are needed to
read it.

This guide then covers repository layout, model exploration, and local checks.
If you want to contribute, read [`CONTRIBUTING`](../../CONTRIBUTING.md)
afterwards.

## What DE4SDV is working on

DE4SDV applies product-line engineering to SDVs. It models variability across
subsystems (such as ADAS, operating systems, and core software) explicitly as
configurable architectures. This enables comparison of alternatives,
transparent trade-offs, and lifecycle-wide assurance.

The project uses the ASELCM three-system framing to keep scopes distinct (see
[ADR 0004](../architecture-decisions/0004-adopt-aselcm-three-system-framing.md)):

- **System 1** — the configurable SDV product line and configured
  vehicle/software variants (the engineered system).
- **System 2** — the DE4SDV life-cycle engineering and assurance system: the
  models, processes, and evidence structures in this repository.
- **System 3** — the open innovation ecosystem: governance, standards,
  methodology, contributors, and upstream projects that evolve System 2.

Most day-to-day work happens in System 2: SysML v2 model increments that
produce reviewable artifacts, trace links, and evidence.

## Repository layout at a glance

| Area | What lives there |
|---|---|
| `docs/` | Human-facing documentation: this guide, guides, terminology, ADRs, runbooks |
| `approach/` | Process set, framework, ontology, and viewpoint guidance |
| `methodologies/` | The DE4SDV method: increment workflow, process mapping, SAF viewpoint map, pilots |
| `textual-notation-of-model/` | The SysML v2 systems model: method packages, SAF viewpoints, feature packages (AEBS, middleware) |
| `model-based-product-line-engineering/` | Feature models, configurations, shared assets, product models |
| `implementation/` | Reference implementations with reproducible evidence (e.g. Autoware AEBS benches) |
| `deployment/` | Reproducible deployment assets for public services |
| `compliance/`, `continuous-homologation/`, `configuration-management/` | Safety, security, evidence, baseline structures |
| `simulation/`, `digital-twin/`, `digital-continuity/`, `sysmlv2-api/` | Simulation, twin, traceability, and API integration assets |
| `devsecops/` | Current control status and next security-automation actions |
| `scripts/`, `tools/` | Repository checks and tooling (including the model viewer) |

The curated authority and lifecycle map lives in
[`docs/repository-tree.md`](../repository-tree.md). Run `git ls-files` for a
complete tracked-file inventory.

## Explore the model

The core artifact is the SysML v2 systems model under
`textual-notation-of-model/`. The easiest way to explore it is the model
viewer:

- Public read-only instance: <https://viewer.de4sdv.org>
- Locally, serving **your own working tree and unmerged branches**:

```bash
python -m tools.sysml_html_viewer.serve --repo . --port 8787
# open http://127.0.0.1:8787/
```

In the viewer you can browse the model tree, read member documentation, and
open every declared view (the diagrams SysIDE renders from the model). You can
also hover elements and connections for tooltips, jump to definitions, and
inspect viewpoints and concerns. See the
[model viewer guide](../guides/model-viewer.md) for all features.

The read-only SysML v2 API at <https://sysml-api.de4sdv.org> serves the same
baseline. To explore it beyond the browser, see
[query the public model via MCP](../guides/query-the-public-model-via-mcp.md).
That guide also shows how an AI agent can ask semantic questions against the
exact reviewed revision.

If you prefer the source, start here:

- `textual-notation-of-model/packages/methods/saf/SAF_Viewpoints.sysml` —
  GfSE SAF viewpoints used by DE4SDV
- `textual-notation-of-model/packages/methods/de4sdv/` — DE4SDV method
  packages (context, stakeholders, product line, viewpoints)
- [ADAS/AD](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md) — the AEBS product needs, requirements and vehicle behavior
- [Verification](../../textual-notation-of-model/packages/shared-assets/verification/VIEWS.md) — the engineering obligations, simulation and read-only instrument
- `textual-notation-of-model/packages/shared-assets/platform-software/` — the
  living platform-software shared-asset model slices

Read the [model element guide](../guides/sysml-elements.md) to understand the
element kinds in these files and why DE4SDV uses them. It covers packages,
parts and ports, requirement candidates, verification cases, evidence items,
and views. It is also published in the model viewer under **Elements**.

## Understand the process

DE4SDV builds the model in small, reviewable increments. Each increment walks
a 12-phase sequence (numbered 0–11). It moves from framing, operational
context, needs, and requirements through functional/logical architecture,
physical realization, variability, V&V and evidence, to the baseline decision
and published views.

Key documents:

| Document | Answers |
|---|---|
| [`methodologies/sysmod-sysmlv2/process-mapping.md`](../../methodologies/sysmod-sysmlv2/process-mapping.md) | The logical order of work: 12 phases, feedback loops, viewpoint flow per phase |
| [`methodologies/sysmod-sysmlv2/increment-workflow.md`](../../methodologies/sysmod-sysmlv2/increment-workflow.md) | The repeatable contribution pattern: entry criteria, phase table, increment sizes, review questions |
| [`approach/process-set/README.md`](../../approach/process-set/README.md) | The catalog of reusable processes by system layer |
| [`methodologies/sysmod-sysmlv2/saf-viewpoint-map.md`](../../methodologies/sysmod-sysmlv2/saf-viewpoint-map.md) | Which viewpoints to select for which kind of increment |
| [`methodologies/sysmod-sysmlv2/artifact-map.md`](../../methodologies/sysmod-sysmlv2/artifact-map.md) | How method concepts map to repository artifacts |
| [`docs/guides/drive-an-increment-with-the-method-tools.md`](../guides/drive-an-increment-with-the-method-tools.md) | How the Method Check evaluates an increment and names its next obligation |

Two rules you will meet constantly:

- **Feature/common-capability rule** — a characteristic is a *feature* only
  when it distinguishes one member product from another. What every member
  product has is common by default: phase 3 records only the feature
  candidates an increment adds.
- **Needs ≠ requirements** — stakeholder needs (problem space) stay separate
  from verifiable design-input requirements.

## Run the repository checks

```bash
python scripts/check_repo.py
python scripts/smoke_test.py
git diff --check
```

These are quick local checks, not the complete PR gate. Public CI also checks
documentation links, runs the complete project test suite, and runs isolated
bench unit/contract suites. See the [CI workflow](../../.github/workflows/ci.yml)
and [contribution workflow](../../CONTRIBUTING.md#pull-request-workflow) for
details. Model changes also get licensed SysML v2 validation and the advisory
Method Check. See [`CONTRIBUTING`](../../CONTRIBUTING.md#sysml-v2-validation-gate)
for the two validation paths.

## Make your first contribution

1. Read [`CONTRIBUTING`](../../CONTRIBUTING.md) — it explains contribution
   sizes (XS–L), lanes, the issue-first rule for larger work, and the PR
   workflow.
2. Pick a small, focused improvement. Examples include a documentation fix,
   terminology addition, trace link, or an issue marked as good for newcomers.
3. Open an issue if the change is larger than a typo or small clarification.
4. Submit a pull request and answer the review questions from the
   [increment workflow](../../methodologies/sysmod-sysmlv2/increment-workflow.md#review-questions).

For real-time coordination, DE4SDV uses Mattermost at <https://chat.de4sdv.org>
(invite-only; request an invite through the issue template — see
[`COMMUNICATION`](../../COMMUNICATION.md)).

## Learn the terms

The [glossary](../terminology/glossary.md) defines the project vocabulary used
across the model and docs. It covers SDV, product line, feature model, digital
thread, System 1/2/3, increment, phase, record, and viewpoint-related terms.

## Name things consistently

Naming, identifiers, and abbreviations follow the authoritative
[naming conventions](../naming/naming-conventions.md). That page includes the
identifier-prefix and subject-namespace registries explaining what
`INC-AEBS-010`, `REQ-AEBS-014`, or `EVID-MW-011` mean. `check_repo.py`
enforces the objective rules via `scripts/check_naming.py`.

## Repository conventions

- Directory names are Git-friendly kebab-case, with corrected spellings
  (for example `continuous-homologation`, not `continous-homologation`).
- Keep documents short and concrete; explain the user problem first, then
  the technical solution.
- Decisions go into Architecture Decision Records under
  `docs/architecture-decisions/`; see the [ADR index](../architecture-decisions/README.md).
- Never present examples as certified or homologated artifacts, and never
  claim compliance without traceable evidence.

## Next steps

- Read the [project charter](../project-goals/project-charter.md) for the
  full vision and scope.
- Browse the [roadmap](../../ROADMAP.md) to see what is in flight.
- [Follow an AEBS requirement](../../methodologies/sysmod-sysmlv2/pilots/aebs-needs-requirements.md)
  from a stakeholder need to the questions that still need answers.
