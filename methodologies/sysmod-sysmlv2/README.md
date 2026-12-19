# SYSMOD SysML v2 Methodology

DE4SDV uses a SYSMOD-inspired modeling workflow for incremental SysML v2 model development. This methodology area records how DE4SDV adopts and tailors the public MBSE4U SYSMOD SysML v2 library for software-defined vehicle product-line engineering and assurance work.

## Intent

The method provides a shared modeling sequence for contributors:

1. frame the problem and brownfield context,
2. identify stakeholders and concerns,
3. define the System of Interest and its context,
4. derive needs and requirements,
5. describe use cases and interactions,
6. develop functional, logical, and product architecture views,
7. connect product-line variability to configured product models,
8. link requirements, model elements, evidence, and baselines.

## Adoption model

DE4SDV does not redefine SYSMOD from scratch. It resolves the exact-pinned
upstream package through Sysand, confines reuse to a DE4SDV adapter, and adds
DE4SDV-specific guidance for:

- software-defined vehicle product-line engineering,
- model-based product-line engineering,
- digital continuity and traceability,
- evidence and baseline management,
- continuous homologation support,
- open-source contribution and review workflows.

## Current maturity

This repository develops the method through small, reviewable increments.
Under [ADR 0029](../../docs/architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md),
engineering Phases 1 to 10 evolve living shared assets under
`textual-notation-of-model/packages/shared-assets/`. Active `INC-*` work
packages move to GitHub Issues and Milestones, and closed baselines move to
`configuration-management/baselines/`. Package reuse does not replace existing
model artifacts and creates no compliance claims.

## Files

- [`upstream`](upstream.md) separates the historical source review from the current exact-pinned package dependency.
- [`upstream-compatibility-report`](upstream-compatibility-report.md) records draft questions for upstream review; it has not been sent.
- [`de4sdv-tailoring`](de4sdv-tailoring.md) explains how DE4SDV specializes the upstream library concepts.
- [`process-mapping`](process-mapping.md) defines the DE4SDV method process sequence across the three-system layers and 12-phase increment workflow.
- [`increment-workflow`](increment-workflow.md) defines the generic repeatable increment workflow for features, architecture, toolchain, and evidence work.
- [`saf-viewpoint-map`](saf-viewpoint-map.md) maps GfSE SAF viewpoint families to DE4SDV increment outputs.
- [`artifact-map`](artifact-map.md) maps method concepts to DE4SDV repository artifacts.
- [`review-checklist`](review-checklist.md) provides a checklist for future method/model contributions.
- [`pilots/aebs-pilot-charter`](pilots/aebs-pilot-charter.md) applies the method to an AEBS regulatory-aligned feature pilot without claiming compliance.
- [`pilots/aebs-increment-framing.yaml`](pilots/aebs-increment-framing.yaml) records the first machine-readable AEBS increment framing baseline before operational and functional modeling starts.
- [`pilots/aebs-operational-context.yaml`](pilots/aebs-operational-context.yaml) defines the first structured AEBS operational-domain slice.
- [`pilots/aebs-operational-story`](pilots/aebs-operational-story.md) presents the same operational slice in reviewer-facing narrative form.
- [`pilots/aebs-needs-requirements.yaml`](pilots/aebs-needs-requirements.yaml) records the AEBS needs, draft requirements, traceability, V&V planning, gaps, and acceptance criteria.
- [`pilots/aebs-needs-requirements`](pilots/aebs-needs-requirements.md) presents the same needs/requirements slice in reviewer-facing form.
- [`pilots/aebs-functional-architecture.yaml`](pilots/aebs-functional-architecture.yaml) records the AEBS functional responsibilities, functional items, draft requirement trace, candidate VSS mappings, and gaps.
- [`pilots/aebs-functional-architecture`](pilots/aebs-functional-architecture.md) presents the same functional behavior and candidate signal slice in reviewer-facing form.
- The [AEBS and HMI snapshot](../../configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md) identifies the original AEBS framing record.
- [`../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_operational_context.sysml`](../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_operational_context.sysml) binds the driver, vehicle target and road environment to the same vehicle context.
- [AEBS product needs and requirements](../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_needs_requirements.sysml) describe the product line and its members.
- [AEBS assurance needs and requirements](../../textual-notation-of-model/packages/shared-assets/verification/aebs_assurance_needs_requirements.sysml) describe the engineering work.
- [`../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_functional_architecture.sysml`](../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_functional_architecture.sysml) defines the vehicle-target flow that the subject vehicle performs.
