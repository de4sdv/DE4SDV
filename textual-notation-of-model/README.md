# Model

SysML v2 and related model assets. Keep examples small and traceable.

## Method alignment

DE4SDV SysML v2 artifacts align with [`../methodologies/sysmod-sysmlv2/`](../methodologies/sysmod-sysmlv2/).
The packages under `packages/methods/de4sdv/` already tailor that SYSMOD reference
for DE4SDV context, stakeholders, product lines, concerns, and viewpoints.

## Method packages

DE4SDV method packages reuse external method patterns selectively. They are not
full implementations of upstream methods. Each package states the source pattern
it adapts and the DE4SDV-specific tailoring.

- [`packages/methods/de4sdv/de4sdv_increment_governance.sysml`](packages/methods/de4sdv/de4sdv_increment_governance.sysml)
  defines the `DE4SDV_IncrementGovernance` package for bounded increment
  episodes (`EngineeringIncrement`), framing/scope/gap/decision/ADR items,
  `SystemLayer` framing tags, and `DE4SDVEvidenceBaseline`.
- [`packages/methods/de4sdv/de4sdv_requirements_kernel.sysml`](packages/methods/de4sdv/de4sdv_requirements_kernel.sysml)
  defines the `DE4SDV_RequirementsKernel` package for `ProblemStatement`,
  `StakeholderNeedCandidate`, `RequirementCandidate`, `EvidenceContract`, and
  `RegulatoryConstraintCandidate`. It adapts upstream seams without vendoring
  upstream libraries.
- [`packages/methods/de4sdv/de4sdv_assurance_vocabulary.sysml`](packages/methods/de4sdv/de4sdv_assurance_vocabulary.sysml)
  defines the `DE4SDV_AssuranceVocabulary` package for `AssuranceClaim`,
  `AssuranceArgument`, and `AssuranceCounterClaim` items outside the
  requirement lineage.
- [`packages/methods/de4sdv/de4sdv_stakeholders.sysml`](packages/methods/de4sdv/de4sdv_stakeholders.sysml)
  defines reusable DE4SDV stakeholder role definitions and lightweight
  risk/effort/category metadata for native SysML v2 `stakeholder` parameters.
- [`packages/methods/de4sdv/de4sdv_product_line.sysml`](packages/methods/de4sdv/de4sdv_product_line.sysml)
  defines reusable product-line semantics such as `SDVProductLine`,
  `ProductLineMemberProduct`, `CommonProductLineCapability`, and native SysML v2
  `variation` / `variant` patterns for deferred product-line choices. Feature
  packages should import these rather than redefining product-line/common-
  capability vocabulary locally or inventing generic variation-point part definitions.
- [`packages/methods/de4sdv/de4sdv_operational_context.sysml`](packages/methods/de4sdv/de4sdv_operational_context.sysml)
  defines `SystemContext`, operational actor roles (`SubjectVehicle`, `Driver`,
  `RoadEnvironment`, `OperationalTarget`, `VehicleTarget`), `Scenario`
  occurrences, and ODD specification items for feature operational-context
  slices.
- [`packages/methods/de4sdv/de4sdv_method_concerns_and_viewpoints.sysml`](packages/methods/de4sdv/de4sdv_method_concerns_and_viewpoints.sysml)
  defines the DE4SDV method-governance viewpoint kernel as the top-level
  `DE4SDV_MethodViewpoints` package. It contains DE4SDV-specific viewpoints
  that do not map to any published SAF viewpoint: increment framing,
  product-line classification, and regulatory scope without compliance claim.
- [`packages/methods/saf/SAF_Viewpoints.sysml`](packages/methods/saf/SAF_Viewpoints.sysml)
  defines the SAF viewpoint kernel as the top-level `SAF_Viewpoints` package.
  It contains GfSE SAF viewpoint and concern definitions used across DE4SDV
  feature and architecture increments, matching published SAF names.
  Contributors add new SAF viewpoints incrementally as DE4SDV increments need
  them.

Additional files under [`packages/methods/de4sdv/`](packages/methods/de4sdv/)
define the increment workflow, method process, conformance, and SYSMOD adapter
(`de4sdv_increment_workflow.sysml`, `de4sdv_method_process.sysml`,
`de4sdv_method_conformance.sysml`, `de4sdv_sysmod_adapter.sysml`). That folder
also defines ontology rules, product-line derivation, and trace vocabulary
(`de4sdv_ontology_validation_rules.sysml`,
`de4sdv_product_line_derivation.sysml`, `de4sdv_trace_vocabulary.sysml`). Living
150% shared-asset domain packages live under
[`packages/shared-assets/`](packages/shared-assets/) (`adas-ad`, `ee-vehicle-network`,
`hmi`, `platform-software`, `vehicle`, `verification`).
Shared platform packages live under
[`packages/architecture/`](packages/architecture/). Reference configurations
remain in [`packages/features/`](packages/features/).
The [HMI display](packages/shared-assets/hmi/hmi_display_system.sysml) owns
its boundary, concerns and design limits. See its
[design views](packages/shared-assets/hmi/VIEWS.md),
[configured product](packages/features/hmi/hmi_display_variability_configuration.sysml)
and [verification environment and cases](packages/shared-assets/verification/hmi_verification.sysml).

Feature packages import from both packages and select the relevant
`viewpoint def` elements. Each feature package adds feature-specific concern
usages and view-local viewpoint usages inside concrete views. DE4SDV defers
reusable `view def` elements until cross-feature view construction recipes add
filters, rendering, and composition logic.

## Context modeling scope

Future context models should preserve the ASELCM-aligned DE4SDV scope:

- System 1: configurable SDV product line and configured vehicle/software
  variants.
- System 2: DE4SDV life-cycle engineering and assurance system.
- System 3: DE4SDV open innovation ecosystem.

The planned `textual-notation-of-model/context/de4sdv_aselcm_context.sysml`
file does not exist yet. The context spike model lives in
[`snapshots/de4sdv-context-spike.sysml`](snapshots/de4sdv-context-spike.sysml),
and shared entities live in
[`packages/methods/de4sdv/de4sdv_operational_context.sysml`](packages/methods/de4sdv/de4sdv_operational_context.sysml).

## Live repository and generated views

GitHub holds the reviewed publication baseline for textual SysML models,
generated views, documentation, and validation evidence. A read-only public
SysML v2 API serves validated baseline imports (`ADR 0011`, `ADR 0013`).
Eclipse SysON remains the pilot GUI tool, while package views render into
`packages/**/diagrams/` and `packages/**/VIEWS.md`.

The two views under `views/` remain manual SysON spike export placeholders
(`status: syson-spike-exported`) without automated SysON sync:

### System context

![DE4SDV System Context](views/system-context/system-context.svg)

Source metadata:
[`views/system-context/manifest.json`](views/system-context/manifest.json)

### Life-cycle engineering system

![DE4SDV Life-Cycle Engineering System](views/lifecycle-engineering-system/lifecycle-engineering-system.svg)

Source metadata:
[`views/lifecycle-engineering-system/manifest.json`](views/lifecycle-engineering-system/manifest.json)

## Validation

Do not treat local SysML validation as a routine contributor or agent gate for
DE4SDV. Repository work should separate:

1. **Public repository checks** that contributors and agents can run without
   privileged secrets:

```bash
python scripts/check_repo.py
python scripts/smoke_test.py
git diff --check
```

2. **Semantic review** against the SysML v2 specification, DE4SDV ontology, and
   project modeling rules.

3. **Privileged SysML validation evidence**, when available from GitHub Actions
   or a maintainer-run environment. Report this evidence separately from
   semantic quality.

The repository root is also a Sysand project. `sysand-lock.toml` pins the
SysIDE grid-view definitions used for requirement tables and allocation
matrices. On a supported host, resolve the lock before validation or rendering:

```bash
python -m pip install sysand==0.1.0
sysand sync
```

The privileged workflow validates the textual model and renders topology and
behavior diagrams. It also exports grid views as CSV and generates
reviewer-facing SVG tables and matrices from those CSV files. The SysML view
and SysIDE CSV remain the semantic source; `scripts/render_grid_csv.py` only
formats the exported grid.

A maintainer can still run local SysML validation with Sensmetry SysIDE/SysML
tooling on a supported host. Agents must not run local SysML validation unless
explicitly asked.

## Libraries

- [`libraries/covesa-vss-sysmlv2`](libraries/covesa-vss-sysmlv2/) — draft
  Sysand-managed SysML v2 interchange project for COVESA VSS leaf signals.
  The generated package uses SysML v2 standard quantity/unit library references
  instead of copying the VSS unit and quantity YAML definitions. The adjacent
  `DE4SDV_VSS_Extensions` package contains DE4SDV candidate extension signals
  for reviewed gaps such as AEBS-specific override, command, failure, and
  evidence-event semantics. Keep those candidate signals separate from the
  generated upstream snapshot until reviewers assess and propose them upstream.
