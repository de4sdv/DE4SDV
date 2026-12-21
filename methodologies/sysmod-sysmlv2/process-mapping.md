# DE4SDV Method Process

The process sequence for DE4SDV's incremental SysML v2 workflow.
Focuses on the **logical order of work** — not on method details, role
assignments, or product templates.

DE4SDV selectively adapts external MBSE process patterns through its
own method packages under
`textual-notation-of-model/packages/methods/de4sdv/`. It does not
implement any external methodology wholesale.

## Process correspondence

Under [ADR 0029](../../docs/architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md), living shared-asset domains follow Phases 1 to 10 plus View Publication (`DE4SDV_IncrementWorkflow::LivingModelWorkflow`). Active `INC-*` framing lives in GitHub Issues and Milestones ([engineering-increment.yml](../../.github/ISSUE_TEMPLATE/engineering-increment.yml)). Closed baselines live in [configuration-management/baselines/](../../configuration-management/README.md) with annotated Git tags. The legacy 12-phase increment workflow below (Phases 0 to 11) stays for unmigrated `packages/features/` slices.

| Process area | DE4SDV system layer | DE4SDV phases |
|---|---|---|
| Methodology and infrastructure setup | System 3 (governance) | outside increment |
| Methodology evolution and feedback | System 3 (methodology evolution) | outside increment |
| Problem analysis and requirements | System 2 (engineering) | 0–5, 10 |
| Architecture and realization | System 2 (engineering) | 6–9, 10–11 |

Structural notes:

- DE4SDV expresses all model semantics in SysML v2 (packages, metadata,
  concern/view, textual notation). External profile stereotypes are not
  carried forward; equivalent semantics are expressed as SysML v2
  metadata features, package-level definitions, or enumeration literals.
- DE4SDV adds product-line variability, evidence/continuous
  homologation, and open-source PR review as first-class process steps.

## System 3 setup (before any increment)

Do this once, then revisit when the method itself evolves.

1. **Tailor the methodology** — confirm the DE4SDV tailoring policy
   ([`de4sdv-tailoring.md`](de4sdv-tailoring.md)). Select which
   patterns to adapt vs skip for this project cycle.
2. **Set up the modeling environment** — the SysML v2 textual notation
   toolchain plus GitHub PR review. No proprietary tool license
   required.
3. **Deploy and train** — ensure contributors read the
   [increment workflow](increment-workflow.md) and tailoring docs.
   Keep onboarding lightweight.
4. **Methodology feedback** — evaluate whether the tailored method works during
   increments. Feed lessons back into System 3 ADRs and methodology docs.

## System 2 increment iteration (the main loop)

Each increment walks phases 0–11 from the
[increment workflow](increment-workflow.md).

**The phase numbers describe logical dependency, not a rigid timeline.**

Phase 5 logically needs phase 4 to exist first — but that does not mean
you must fully finish phase 4, lock it, and never return. In practice you
do a rough pass through early phases, start later phases, learn
something new, and loop back to refine. For example, you might be
working on phase 7 (logical architecture) and discover a missing or
wrong requirement in phase 5. You go back, fix the requirement, then
continue. This is expected and normal.

```mermaid
graph TD
    P0[Phase 0: Increment framing]
    P1[Phase 1: Concern framing]
    P2[Phase 2: Operational context]
    P3[Phase 3: Capability/feature semantics]
    P4[Phase 4: Needs]
    P5[Phase 5: Requirements]
    P6[Phase 6: Functional architecture]
    P7[Phase 7: Logical architecture]
    P8[Phase 8: Physical/software realization]
    P9[Phase 9: Variability and configuration]
    P10[Phase 10: V&V and evidence]
    P11[Phase 11: Baseline]

    P0 --> P1 --> P2 --> P3 --> P4 --> P5
    P5 --> P6 --> P7 --> P8 --> P9 --> P10
    P10 --> P11

    P8 -->|"when enabling-system evidence is needed"| RP[Realization-readiness probe]
    RP --> RI[Implementation and toolchain inspection]
    RI --> RE[Observed constraint or enabling evidence]
    RE -->|"proceed"| P9
    RE -.->|"refine requirements"| P5
    RE -.->|"refine architecture or realization"| P7
    RE -.->|"plan verification"| P10

    P7 -.->|"refine requirements"| P5
    P8 -.->|"refine architecture"| P7
    P10 -.->|"refine needs"| P4
    P6 -.->|"refine context"| P2
```

Solid arrows show the forward logical sequence. Dashed arrows show
typical feedback loops — going back to refine earlier phases is
expected, not a failure.

### Cross-phase realization-readiness control

A realization-readiness probe is a control around Phase 8, not a new phase.
Use a probe when the selected software or physical realization depends on an
enabling system. Examples include a build host, toolchain, hypervisor, runtime,
simulator, or verification environment.

Run the probe before source synchronization, large builds, deployment, or
runtime evidence collection. The probe should:

1. state the realization question;
2. compare the candidate enabling system with the required capability envelope;
3. perform a bounded implementation, toolchain, or environment inspection;
4. retain the observed constraint or enabling evidence;
5. update SysML assumptions, constraints, allocations, or gaps;
6. update YAML planning/index metadata; and
7. record a disposition: proceed, re-scope, or defer.

A probe can return to requirements, logical architecture, physical/software
realization, or V&V planning. A passing host probe only establishes
enabling-system readiness for the stated scope. It does not prove target-runtime
interoperability, product acceptance, safety, certification, or production
readiness.

### Phase 0 — Increment framing

Frame the increment scope, owner, engineering question, and
assumptions. Produce an increment charter YAML + SysML v2 package.
Under ADR 0029, living-model framing moves to GitHub Issues and
Milestones. This phase stays for unmigrated legacy slices only.

### Phase 1 — Concern framing

Identify stakeholders, concerns, and risks. Select SAF viewpoints.
Stakeholder definitions use SysML v2 metadata features and DE4SDV
method package part definitions. Each concern has a native stakeholder
member, and a viewpoint of a view of the increment frames it (rule 14 of the
[increment workflow](increment-workflow.md#method-rules-and-the-increment-workflow-model)).

### Phase 2 — Operational context

Define system boundary, actors, interfaces, and operational scenarios.
Expressed as a SysML v2 package with part definitions, connections, and
flows in textual notation. Actor kinds become enumeration literals in a
DE4SDV method package. A member product's context and story hold System 1
roles only. Each use case binds its subject to the system of interest and its
actors to context parts (rule 9 of the
[increment workflow](increment-workflow.md#method-rules-and-the-increment-workflow-model)).

### Phase 3 — Capability/feature semantics

Record the feature-model delta: the feature candidates the increment adds,
per the feature/common-capability rule in the
[increment workflow](increment-workflow.md#featurecommon-capability-rule).
Core elements are common by default and get no record; constraints go to
phase 5 and evidence to phase 10. This is a DE4SDV-specific step.

### Phase 4 — Needs

Derive stakeholder needs from concerns. Keep needs separate from
requirements. Need metadata (obligation, stability, motivation) is
expressed as SysML v2 metadata features on requirement definitions.

### Phase 5 — Requirements

Derive verifiable design-input requirements with verification methods
and trace links. Add product-line variability constraints. Verification
relationships are expressed as SysML v2 satisfaction or verification
metadata links.

### Phase 6 — Functional architecture

Functional breakdown, flows, interfaces, and behavior slices.
Activities become SysML v2 action/flow definitions in textual notation.
State machines for system processes become SysML v2 state definition
constructs.

### Phase 7 — Logical architecture

Logical structure, exchanges, and allocation/mapping from functions to
conceptual elements. Expressed as SysML v2 part/connection/flow
definitions. Allocation becomes explicit metadata, not a diagram
annotation.

### Phase 8 — Physical/software realization

Concrete software, hardware, deployment, and tool elements. Include
adapter layer between application and middleware. Concrete part
definitions carry vendor/size/interface properties as SysML v2
attributes. For each logical or semantic information item crossing into the
concrete software boundary, create or update a recurring system-to-software
signal mapping. That mapping records the qualified source item, software
contract message/field, and physical adapter endpoints and direction. It also
records unit/type/timing and quality semantics, transformation rule, realization
status, and evidence or gap. A candidate or deferred mapping is acceptable for a
draft increment when the exact service contract is not pinned; an unrecorded
mapping is not. In SysML, the mapping is an allocation typed
`SystemToSoftwareSignalMappingCandidate` that owns a
`LogicalToSoftwareSignalMappingRecord`. The record's short name is the mapping
ID. The allocation's ends, typed ports, and connections give the source,
endpoints, and direction. The record's members carry the remaining fields (see
rule 13 of the [increment workflow](increment-workflow.md) for the shape and
advisory checks).

### Phase 9 — Variability and configuration

Variation points, feature configurations, and product-model
applicability. Feature models become SysML v2 packages with variation
points and configuration expressions. This is a significant DE4SDV
extension. The increment declares at least one configured product, and
exactly one feature configuration configures each (rule 16 of the
[increment workflow](increment-workflow.md#method-rules-and-the-increment-workflow-model)).

### Phase 10 — V&V and evidence

Verification cases, validation scenarios, and evidence records with
explicit
[evidence status vocabulary](increment-workflow.md#evidence-status-vocabulary).
The success criteria that verification checks are stated on each
requirement (phase 5), not as separate acceptance-criterion elements.
Connect to the
[continuous-homologation evidence register](../../continuous-homologation/evidence-register.md).
Verification cases are SysML v2 case definitions with verification
metadata.

### Phase 11 — Baseline

Decide what the increment accepts, defers or invalidates, and publish the
views that show it. The increment has one baseline decision that states its
disposition, and each open gap states its disposition (rule 16 of the
[increment workflow](increment-workflow.md#method-rules-and-the-increment-workflow-model)).
The increment publishes at least one view. Each view of the increment has a
viewpoint that frames a concern and exposes model content (rule 15). An
advisory check names each applicable phase whose content no view shows.
The pull request and its review stay outside the model. Feed lessons back
to System 3.

The increment ends here. Rework iterates the same increment; a new
increment starts at phase 0 from a new engineering question, never as a
continuation of this one. Under ADR 0029, living models publish views
through View Publication. Closed baselines live in
`configuration-management/baselines/` with annotated Git tags.

## Views and variability per phase

The [views-per-phase list](increment-workflow.md#views-per-phase) of the
increment workflow defines the views each phase publishes, with their viewpoint
definitions and proven forms. That single list applies to every increment, with
one view per SAF question answered. See [`saf-viewpoint-map.md`](saf-viewpoint-map.md)
for the viewpoint definitions and the domain mapping. The table below keeps
what the phases decide about variability.

| Phase | Variability concerns |
|---|---|
| 0 — Increment framing | Product-line scope is recorded here; feature candidates are recorded in phase 3 |
| 1 — Concern framing | — |
| 2 — Operational context | Operational capabilities may vary by variant |
| 3 — Capability/feature semantics | Core variability decision: the feature candidates the increment adds; core elements are common by default |
| 4 — Needs | Needs may be variant-specific |
| 5 — Requirements | Requirements vary with the features that bring their system of interest (rule 5 of the [increment workflow](increment-workflow.md#method-rules-and-the-increment-workflow-model)) |
| 6 — Functional architecture | Functional structure may contain variation points |
| 7 — Logical architecture | Logical elements may vary by configuration (sensor suites, compute platform) |
| 8 — Physical/software realization | Physical/software realization contains explicit variation points (platform stack, middleware, sensing) |
| 9 — Variability and configuration | Explicit configuration and product-model assembly — consolidates variability decisions from earlier phases |
| 10 — V&V and evidence | Verification must cover configured variants |
| 11 — Baseline | — |

Variability is not confined to Phase 9. It is a cross-cutting concern starting at
Phase 3 with the feature candidates an increment adds. It runs through
requirements and architecture via variant-specific constraints and variation
points. Phase 9 consolidates it by assembling feature models, configurations,
and product models. Phase 9 is where variability is explicitly configured — but
the decisions that feed it are made throughout the earlier phases.

Phase 3 and Phase 9 are sequential, not redundant. Phase 3 records the feature
candidates an increment adds as the feature-model delta, decided before
requirements and architecture. Core elements are common by default and get no
record. Phase 9 takes the variation points accumulated through phases 6–8
(sensor suite options, middleware alternatives, platform stack choices). It
assembles them into configured product models. Requirements vary through their system of interest or through PLEML
`#FeatureBinding` and `#DerivedVariantBinding` links in `feature-models/`
targeting shared assets (rule 5 of the
[increment workflow](increment-workflow.md#method-rules-and-the-increment-workflow-model)).
Phase 9 compiles feature configurations into unified `@PLEML::FCFGB`
product models.
A feature candidate from Phase 3 becomes a variation point in Phase 9 once
member-product variability is shown; core elements are shared assets.

Each phase consumes the views published by earlier phases. For example, phase 5
(requirements) consumes phase 2 operational context views and phase 4
stakeholder needs. It produces verifiable requirements with trace links back
to both. Phase 10 (V&V) consumes requirements from phase 5 and architecture from
phases 6–8 to produce verification cases and evidence records.

## Phase-to-artifact map

Use the model views to review each phase. Start with the
[AEBS requirement review](pilots/aebs-needs-requirements.md) for a worked example.
The [platform view index](../../textual-notation-of-model/packages/shared-assets/platform-software/VIEWS.md)
links each view to its source and diagram. See the [model element guide](../../docs/guides/sysml-elements.md)
for the notation.

The vehicle-target AEBS architecture lives in `shared-assets/adas-ad/`.
The [simulation and assurance models](../../textual-notation-of-model/packages/shared-assets/verification/VIEWS.md)
keep the candidate software and test assets as siblings on the bench.
The deployment shows the signal paths, not a production installation.
The later host inspection does not identify the hardware of the earlier run.

| Phase | AEBS slices | Platform-software living domain (`packages/shared-assets/platform-software/` & `verification/`) |
|---|---|---|
| 0 — Increment framing | [original framing record](../../configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md) | [System, assumptions and open gaps](../../textual-notation-of-model/packages/shared-assets/platform-software/platform_software_system.sysml) |
| 1 — Concern framing | product and assurance concerns in the two needs sources | stakeholder/concern parts across the living domain views |
| 2 — Operational context | `aebs_operational_context.sysml` | [Context and stories](../../textual-notation-of-model/packages/shared-assets/platform-software/platform_software_operational_context.sysml) |
| 3 — Capability/feature semantics | `de4sdv_aebs_product_line_scope.sysml` | [PLEML feature model and adapter derivation](../../model-based-product-line-engineering/feature-models/sdv_product_line.sysml) |
| 4 — Needs | `aebsStakeholderNeedsView` and `aebsAssuranceStakeholderNeedsView` | [Needs and validation plans](../../textual-notation-of-model/packages/shared-assets/platform-software/platform_software_needs_requirements.sysml) |
| 5 — Requirements | `aebsRequirementsView` and `aebsAssuranceRequirementsView` | [Requirements and derivation links](../../textual-notation-of-model/packages/shared-assets/platform-software/platform_software_needs_requirements.sysml) |
| 6 — Functional architecture | `aebs_functional_architecture.sysml` | [Functions and requirement allocations](../../textual-notation-of-model/packages/shared-assets/platform-software/platform_software_functional_architecture.sysml) |
| 7 — Logical architecture | `aebs_logical_architecture.sysml` | [Logical subsystem and function allocations](../../textual-notation-of-model/packages/shared-assets/platform-software/platform_software_logical_architecture.sysml) in `VehicleLogicalSystem` |
| 8 — Physical/software realization | `aebs_physical_software_realization.sysml`, `aebs_nominal_physical_software_realization.sysml` (bench coordinator contracts), `verification/aebs_simulation_deployment.sysml` | [Platform services](../../textual-notation-of-model/packages/shared-assets/platform-software/platform_physical_software_realization.sysml), [AAOS SDV](../../textual-notation-of-model/packages/shared-assets/platform-software/platform_aaos_sdv_software_realization.sysml), [Eclipse S-CORE](../../textual-notation-of-model/packages/shared-assets/platform-software/platform_score_software_realization.sysml) |
| 9 — Variability and configuration | variation-modeling gaps in needs slices; configurations in `model-based-product-line-engineering/` | [Configurations](../../model-based-product-line-engineering/feature-configurations/README.md) and [governed member composites](../../model-based-product-line-engineering/product-models/README.md) |
| 10 — V&V and evidence | `verification/aebs_execution_environment.sysml`, `verification/aebs_evidence.sysml` and [the scenario contracts](../../textual-notation-of-model/packages/shared-assets/verification/scenario-manifest.json) | [Platform verification cases](../../textual-notation-of-model/packages/shared-assets/verification/platform_software_verification.sysml) |
| 11 — Baseline | baseline entries and gap docs; generated view index and viewer build | [BL-MW-010-P12](../../configuration-management/baselines/bl-mw-010-p12.md), [BL-MW-011-P12](../../configuration-management/baselines/bl-mw-011-p12.md) |

Use [the baseline register](../../configuration-management/baseline-register.md) for past decisions.
Check the evidence under `implementation/` against the revision and configuration that produced it.
The [middleware evidence record](pilots/middleware-v-and-v-evidence.yaml) points to the retained campaigns.
For model paths and gap IDs in the retained `INC-MW-010` evidence, use the
[archived middleware model](https://github.com/de4sdv/DE4SDV/tree/1ff71fdc0f48bb41aa18f00f38f8d5caf53c6735/textual-notation-of-model/packages/features/middleware)
at `baseline/pre-mbple-consolidation-2026-12`. The same tag preserves the
[original pilot records](https://github.com/de4sdv/DE4SDV/tree/1ff71fdc0f48bb41aa18f00f38f8d5caf53c6735/methodologies/sysmod-sysmlv2/pilots).
The verdicts apply only to the recorded runs.

## Required trace chain

Every substantial increment should try to establish this chain, even if
some links are draft:

```text
Stakeholder concern
  -> Need (provenance: stakeholder, source, rationale; not framing or derivation)
  -> Requirement / constraint
  -> Feature, for a varying requirement only (a core requirement has none)
  -> Architecture element / function / interface
  -> Verification case and validation scenario
  -> Success criteria stated on the requirement
  -> Evidence artifact and evidence status
  -> Baseline or release decision
```

If a link is intentionally missing, record the gap instead of hiding
it.

## Pitfalls

- **Waterfall assumption**: the phase numbering is logical order, not
  mandatory sequential execution.
- **Overmodeling**: default to increment size S. Less is more.
- **Collapsing needs and requirements**: DE4SDV requires explicit
  separation across phases 4 and 5.
- **Skipping evidence**: a planned verification record is acceptable;
  hiding that it is only planned is not.
- **Claiming compliance**: DE4SDV prohibits `certified` or `compliant`
  status unless the responsible authority and scope are explicit.
- **Wholesale external adoption**: DE4SDV selectively adapts, not
  implements. Do not vendor or import a full external library without
  an explicit dependency and validation decision (see
  [upstream](upstream.md)).
