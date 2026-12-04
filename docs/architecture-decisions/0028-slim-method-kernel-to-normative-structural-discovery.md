# ADR 0028: Slim the method kernel to normative structural discovery

## Status

Proposed

Decision date: 2026-12-02. This record documents the kernel slimming and
structural layer discovery adopted across the DE4SDV method kernel and feature
slices.

## Context

The DE4SDV method kernel previously required empty marker supertypes for
architectural traceability. Every system function specialized
`AllocatableFunction`, every logical part specialized `LogicalAllocationElement`,
every physical part specialized `PhysicalAllocationElement`, and every vehicle
compute node specialized `ComputeNodeAllocationElement`.

That pattern created three problems. First, marker supertypes hijacked domain
inheritance and duplicated native SysML v2 concepts (`action`, `part`, and
`allocate`). Second, `DE4SDV_TraceVocabulary` carried three phantom carrier
connection definitions that no model element instantiated. Third, phase 8
compute-node placement relied on package-name suffix heuristics
(`*PhysicalEERealization` and `*PhysicalSoftwareRealization`), which conflicts
with [ADR 0011](0011-import-reviewed-sysml-baseline-into-api.md) identity
discipline.

The method kernel also accumulated unused helper definitions and empty
`constraint` rule stubs in `de4sdv_ontology_validation_rules.sysml`. On `main`,
six need subtypes typed 11 need usages across two files. Five requirement
subtypes typed 8 requirement usages and had 7 specializing slice definitions
across three files. No check, view filter, or test read those subtypes. The old
R003 text block also duplicated kernel pins already held by the model-built
semantic contract.

## Decision

1. **Root-only architectural layer anchors.** Admit five non-semantic metadata
   definitions in `DE4SDV_TraceVocabulary`: abstract `ArchitectureLayerAnchor`,
   `LogicalArchitecture`, abstract `PhysicalRealization`,
   `PhysicalEERealization`, and `PhysicalSoftwareRealization`. Restrict their
   `annotatedElement` targets to `SysML::PartDefinition` and `SysML::PartUsage`.
   Never annotate packages, because System 1 and System 2 parts share packages.
   A non-owned `ref part` inside an anchored root stays outside unless
   explicitly anchored. Per KerML annotation rules, annotations do not inherit
   across specialization. Structural traversal expands slice-local typing
   definitions inside the root's top-level package only, so cross-package
   shared definitions never receive global layer tags.
2. **Structural discovery for phases 6, 7, and 8.**
   - **Phase 6 functions**: discover leaf composite `ActionUsage` elements
     performed or owned by the charter's `systemOfInterest` inside the
     increment scope closure. Exclude workflow steps and verification, use, or
     analysis case actions.
   - **Phase 7 logical elements**: discover leaf composite `PartUsage` elements
     beneath `#LogicalArchitecture` roots. An anchored leaf `PartUsage` with no
     composite children resolves to itself.
   - **Phase 8 physical elements**: discover composite `PartUsage` elements
     beneath concrete `#PhysicalEERealization` or
     `#PhysicalSoftwareRealization` roots (`PhysicalRealization` stays
     abstract). An anchored leaf `PartUsage` with no composite children
     resolves to itself. External `ref part` usages stay outside unless
     explicitly anchored. Hosts outside the increment's system of interest stay
     outside anchored roots.
3. **Uniform native `allocate` across phases 6, 7, and 8.** Keep native SysML v2
   `AllocationUsage` (`allocate <source> to <target>;`) as the canonical
   `allocatedTo` mechanism across all three cross-layer transitions
   (`Requirement -> Function`, `Function -> LogicalElement`, and
   `LogicalElement -> PhysicalElement`). SysIDE `MVD::MatrixView` populates
   matrix cells from `AllocationUsage` and leaves `PerformActionUsage` cells
   blank, so keeping native `allocate` preserves every phase 7 traceability
   matrix while keeping `perform` for phase 6 behavioral execution.
4. **Rigid execution-infrastructure pins.** Identify compute nodes, operating
   systems, and runtimes by validated file-mapped library pins to
   `DE4SDV_ExecutionEnvironments` (`ComputeNode`, `OperatingSystem`, and
   `ExecutionRuntime`). Delete the six role-specific supertypes
   (`VehicleComputeNode`, `EngineeringComputeNode`, `VehicleOperatingSystem`,
   `EngineeringOperatingSystem`, `VehicleExecutionRuntime`, and
   `EngineeringExecutionRuntime`) and replace the phased evidence subclasses
   with orthogonal maturity and method enums on
   `item def ExecutionEnvironmentEvidenceArtifact`. System 1 versus System 2
   deployment roles come from composition context (`#PhysicalEERealization`
   versus `EngineeringExecutionEnvironment`), so the same hardware or OS family
   can appear in both roles without duplicating definitions. Remove
   `ComputeNodeAllocationElement` and all package-name suffix heuristics. This
   keeps the placement rule of the owner decision of 2026-11-28 and replaces how
   checks evaluate it. An anchored root replaces the package-name suffix and
   `PhysicalAllocationElement`, while `ComputeNode` replaces
   `ComputeNodeAllocationElement`.
5. **Strict ADR 0021 physical non-orphan check.** Replace
   `physicalElementCarriesLogicalElement` with `physicalPartEarnsItsPlace`
   (`physicalPartNonOrphan`). Each physical part of the system of interest earns
   its place by an incoming logical allocation, a `SoftwareToNodeAssignment`, a
   native connector, or a requirement dependency. Specializing or composing
   `ComputeNode`, `OperatingSystem`, or `ExecutionRuntime` also qualifies it.
   Allow no sibling-in-composite escape hatch.
6. **Fail-closed allocation check.** By owner decision of 2026-12-03, a
   non-kernel allocation in scope outside the three `allocatedTo` end pairs
   blocks phases 6 to 8. Three declared checks carry that block with
   `architectureAllocationValid`: `functionalArchitectureAllocationValid`,
   `logicalArchitectureAllocationValid`, and
   `physicalArchitectureAllocationValid`. The check judges that allocation as
   its own subject and never withdraws verdicts of other checks. It fails on
   overlapping layer anchors, an unrecognized `PhysicalRealization` anchor, or
   ends that fit no valid end pair. An unreferenced root carrying abstract
   `PhysicalRealization` or a slice-declared specialization leaves other checks
   unchanged. The check reports that root once an allocation names a part
   beneath it.
7. **Normative metatypes, bounded kernel packages, and contract data split.**
   - Split `DE4SDV_MethodContext` into focused bounded-context packages:
     `DE4SDV_IncrementGovernance` (episodes, framing, scope, decisions, gaps,
     ADRs, `enum def SystemLayer`, and `DE4SDVEvidenceBaseline`),
     `DE4SDV_RequirementsKernel` (needs, requirements, evidence contracts, and
     regulatory constraint candidates), and `DE4SDV_AssuranceVocabulary`
     (`item def AssuranceClaim`, `AssuranceArgument`, and
     `AssuranceCounterClaim`). Move `SystemContext` into
     `DE4SDV_OperationalContext` and remove the `OperationalEntity` mixin.
   - Reserve `part def` for structural system and context units. Migrate
     `EngineeringIncrement` subtypes and `Scenario` /
     `ValidationPlanningScenario` to `occurrence def`, and migrate passive
     governance, ODD, regulatory-source, assurance, evidence-baseline, and
     contract-metadata records to `item def`.
   - Separate trace-contract schema definitions (`DE4SDV_TraceVocabulary`, using
     controlled enums `TraceRelationMechanism`, `TraceRelationStrength`, and
     `TraceEndpointUsageKind`) from the contract instances
     (`DE4SDV_TraceContractData`).
8. **Slim kernel and execution-environment declarations.** Delete 36 declarations
   from the governed method kernel: four empty marker supertypes, three phantom
   carrier definitions, two empty increment subtypes (`FeatureIncrement` and
   `NeedsRequirementsIncrement`, merged into `EngineeringIncrement` on
   2026-12-04 because charters declare `applicablePhases`), and 27 redundant
   kernel-internal definitions (including `MethodStack*`, retired need and
   requirement subtypes, `MethodEvaluationExclusion`,
   `DeferredProductLineVariation`, `ProductLineVariantChoice`,
   `DeferredVariantChoice`, `PriorityKind`, `StakeholderCategoryKind`, and two
   unused SYSMOD adapters). The migrated need usages now carry
   `StakeholderNeedCandidate`, and the migrated requirement usages and slice
   definitions now carry `RequirementCandidate`. Deleting
   `MethodEvaluationExclusion` retires decision D3 of
   [ADR 0020](0020-give-ontology-definitions-model-resident-kernel-homes.md)
   because no model element used the definition on `main` and no code read it.
   Add nine
   governed kernel declarations: five layer-anchor metadata definitions, three
   trace-record enums, and `item def OntologyValidationRule`. Replace the ten
   empty `constraint` stubs in `de4sdv_ontology_validation_rules.sysml` with
   `OntologyValidationRule` item records binding each rule identifier,
   statement, and named enforcement target (workflow check identifier,
   `"review"`, or `"none"`), checked by
   `scripts/check_ontology_validation_rules.py`. In
   `execution_environments.sysml`, delete ten role and phase subclasses and add
   two orthogonal enums (46 declarations deleted and 11 added across both
   areas). Upgrade the trace-vocabulary contract to
   `de4sdv.relationship-successor/v2` with explicit structural anchor pins.
9. **Wave 3 deferrals and breaking-rename freeze.** Keep five projection-pinned
   unused classes (`AcceptanceCriterion`, `ArchitectureDecisionRecord`,
   `RegulatoryConstraintCandidate`, `IncrementSize`, and `hasRegulatorySource`
   with `RegulatorySourceAssociation`) and historical projection doc comments
   unchanged in this wave. Decisions 7 and 8 update
   `de4sdv_method_conformance.sysml` only to migrate `MethodEvaluationScope` to
   `item def` and remove `MethodEvaluationExclusion`; deeper conformance
   refactoring stays deferred. Keep `*Candidate` declaration names
   (`RequirementCandidate`, `StakeholderNeedCandidate`, and the eight
   execution-environment candidate types) as accepted naming debt while no
   accepted sibling type exists and lifecycle state stays on `ReqStatus`.
   Freeze kernel declarations against breaking renames after this wave; any
   future consolidation rename must introduce compatibility aliases for one
   release.

## Consequences

- **Normative SysML v2 authoring.** Contributors author plain `action` and
  `part` elements without empty kernel supertypes. Passive records use
  `item def`, work episodes and scenarios use `occurrence def`, and domain
  inheritance stays free for engineering semantics.
- **Smaller governed kernel.** Governed kernel declarations measured by
  `scripts/check_model_projection_coverage.py` drop from 156 to 129 (36 deleted
  and 9 added, zero residual) across focused bounded-context packages with zero
  package-name heuristics. Execution-environment library declarations drop from
  33 to 25 (10 deleted and 2 added).
- **Static closed-world boundary.** Structural discovery evaluates static
  containment beneath anchored roots and native allocations inside one bound
  revision. Dynamic re-binding, behavioral execution, satisfaction, deployment,
  and certification claims remain strictly outside this contract.
- **Migration hygiene.** Existing increments migrate to plain actions, parts,
  native allocations, and root anchors. Follow-up increments (such as
  `INC-EE-002`) author directly in the slimmed form.

## Non-decisions

- Removing or refactoring the five Wave 3 projection-pinned definitions listed
  in Decision 9.
- Renaming `*Candidate` kernel declarations to match ontology identities; kept
  as documented naming debt under the post-wave breaking-rename freeze.
- Adopting `Metaobjects::SemanticMetadata` for `ArchitectureLayerAnchor`. Layer
  anchors intentionally do not inherit across specialization so System 2
  specializations of System 1 roots stay isolated, and JSON export of implied
  `SemanticMetadata` specializations has not been verified across the ingestion
  pipeline.
- Reopening retired predicates (`realizedBy`, `deployedTo`, `constrainedBy`,
  `validatedBy`, and `validatesFitnessForUse`), which remain refused.
- Moving where the grounding of `Function`, `LogicalElement`, and
  `PhysicalElement` lives. Today `de4sdv/semantic/model_contract.py` and
  class-name strings of `TraceRelationRecord` state that grounding.
- Consolidating evidence vocabularies into one enum.
  `ExecutionEnvironmentEvidenceMethod` stands beside the library's
  `VerificationMethodKind`, and slices declare their own status enumerations.
- Introducing kernel allocation definitions for the three governed end pairs.
  Nine slice-local allocation definitions carry no kernel base, and two slices
  declare one shared name.
- Introducing a kernel allocation definition for item-to-item realization. The
  four `LogicalToPhysicalItemRealization` usages in
  `aebs_simulation_deployment.sysml` fit no end pair and sit outside any
  chartered scope. Under the owner decision of 2026-12-03, that slice cannot
  enter a charter before such a definition exists.
- Carrying the category of a need or a requirement.
  `FunctionalRequirementCandidate` is the only category type left. Nothing
  marks a safety, security, product-line, or traceability requirement.
- Adding an end pair for an allocation from a requirement to a logical or
  physical element. Decision 6 blocks such an allocation. A dependency from the
  architecture element to the requirement stays the route.
- Restricting an anchored root to the system of interest. `INC-AEBS-010`
  anchors its observation context. Two observed source roles and their
  executions therefore count as its elements, as they did on `main`.
