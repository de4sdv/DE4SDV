# MBPLE and PLEML shared-assets cleanup: migration plan

**Status:** execution plan for
[ADR 0029](../architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md).
Nothing in this plan is evidence, qualification, or a compliance claim.
**Decision owner:** Orkun Yilmaz. **Date:** 2026-12-07. **Base:** `1ff71fdc`.

## Owner decisions (2026-12-07)

| ID | Decision |
|---|---|
| D1 | Keep governed portfolio admission separate from this modeling cleanup. Candidate configurations still get unified product models with `admitted: false`. |
| D2 | Treat `INC-EE-001` and `INC-EE-002` as variation in time toward one E/E architecture. Collapse both into one living E/E shared asset. |
| D3 | Retire `packages/features/` and frozen per-increment `.sysml` files on `main`. Separate living `packages/shared-assets/` from GitHub `INC-*` work packages and `configuration-management/baselines/`. |
| D4 | Tag `main` (`1ff71fdc`) before moving any model file. Keep old `BL-*-P11` verdicts bound to their executed commits and avoid fresh runtime claims. |
| D5 | Support connected multi-tree PLEML feature models across vehicle, technical/platform, and subsystem variability while keeping System 2 separate. |
| D6 | Keep engineering Phases 1 to 10 in the SysML method model. Re-scope deterministic checks and Semantic MCP from increment charters to domains and product models. |
| D7 | Refactor all six existing domains forward into `packages/shared-assets/`. Delete `packages/features/` completely after the last domain migrates. |

## Target architecture

| Area | Target location and role |
|---|---|
| **Governed scope** | `model-based-product-line-engineering/scoping/` holds planned-member admission decisions. |
| **PLEML feature models** | `model-based-product-line-engineering/feature-models/` holds connected System 1 feature trees and a separate System 2 execution-environment model. |
| **Feature configurations** | `model-based-product-line-engineering/feature-configurations/` holds one `#featureConfiguration` per planned or candidate member product. |
| **Unified product models** | `model-based-product-line-engineering/product-models/` holds one generated read-only `@PLEML::FCFGB` product model per configuration. |
| **Living 150% shared assets** | `textual-notation-of-model/packages/shared-assets/` holds one living model per domain plus reusable `verification/` cases and benches. |
| **Method in the model** | `textual-notation-of-model/packages/methods/de4sdv/` holds Phases 1 to 10 rules and `#MethodCheck` metadata over domains and product models. |
| **Active increments (`INC-*`)** | GitHub Issues, Milestones, and project board fields (`Increment`, `Gate`, `Start date`, `Target date`) track active work packages. |
| **Closed baselines (`BL-*`)** | `configuration-management/baselines/bl-*.md`, external evidence manifests, and immutable Git tags (`baseline/BL-*`) hold frozen historical records. |

### Target `shared-assets/` layout

Aligned with [ADR 0030](../architecture-decisions/0030-adopt-vehicle-reference-logical-and-physical-decomposition.md):

```text
textual-notation-of-model/packages/shared-assets/
  vehicle/             # Level 1 VehicleSystem, VehicleLogicalSystem, VehiclePhysicalSystem, VehicleEERealization, VehicleRequirements
  adas-ad/             # Level 2 ADAS/AD subsystem (Level 3 sensing, driving/AEBS, and ODD monitoring)
  hmi/                 # Level 2 HMI/Cockpit subsystem
  ee-vehicle-network/  # Consolidated zonal E/E vehicle network topology, zonal ComputeNodes, and logical transport
  platform-software/   # Shared Physical Software platform (OS, hypervisor, middleware, runtime, adapters) and logical base services
  verification/        # Living Verification Cases (VC-*) and System 2 bench architectures
```

Living assumptions, open gaps, and ISO/IEC/IEEE 42010 stakeholder concerns stay
inside their owning `shared-assets/<domain>/` package. Domain packages keep
zero feature-model imports; `#FeatureBinding` links sit in the feature-model
wiring layer.

## Stage overview

| Stage | Goal | Key gate before next stage |
|---|---|---|
| **Stage 0** | Accept ADR 0029, tag `1ff71fdc`, and archive pre-refactor baseline notes | Owner approves ADR 0029 and pre-refactor tag exists |
| **Stage 1** | Design connected multi-tree PLEML feature models and bindings | Licensed SysIDE parses feature models and configurations cleanly |
| **Stage 2** | Upgrade PLEML evaluator, receipts, and `@PLEML::FCFGB` generator ([ADR 0027](../architecture-decisions/0027-bind-varying-elements-in-the-feature-models.md)) | Full unit and parity test suite green offline |
| **Stage 3** | Re-scope method-in-the-model, deterministic checks, and Semantic MCP | Continuous domain/product checks pass alongside legacy transition tests |
| **Stage 4** | Consolidate all six domains forward into `shared-assets/` (E/E pilot first) | Each domain PR passes SysIDE, Method Check, and unit tests |
| **Stage 5** | Generate unified product models, cut receipts once, retire legacy conformance code, redeploy API/viewer | Zero legacy files or wrappers remain; privileged receipts, API, and viewer green |

---

## Stage 0: Anchor baseline and accept ADR 0029

**Scope:** Documentation and Git baseline anchoring only. No `.sysml` or Python
files change in this stage.

### Deliverables

1. Review and merge [ADR 0029](../architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md) and this plan.
2. Cut immutable Git tag `baseline/pre-mbple-consolidation-2026-12` on `1ff71fdc` after owner approval.
3. Add concise historical records in `configuration-management/baselines/` for every closed baseline at `1ff71fdc`.
4. Link each baseline note to its commit SHA, retained evidence manifest, and open gaps.

### Historical baselines anchored in `configuration-management/baselines/`

- `BL-MW-010-P12` and `BL-MW-011-P12` (AAOS SDV and Eclipse S-CORE middleware realizations)
- `BL-DRIVING-001-P11` and `BL-DRIVING-002-P11` (AutoE2E closed-loop driving and VisionPilot driver assistance)
- `BL-EE-001-P11` and `BL-EE-002-P11` (zonal E/E architecture and timed zonal E/E)
- `BL-ODD-001-P11` (highway ODD monitoring)
- Pre-refactor snapshot note for AEBS (`INC-AEBS-001` to `INC-AEBS-010`) and HMI (`INC-HMI-001`), which carry no formal `BL-*` ID at `1ff71fdc`

### Exit check

- `python scripts/check_repo.py`, `python scripts/smoke_test.py`, and
  `python scripts/check_prose_clarity.py --base origin/main --worktree` pass.
- Pre-refactor Git tag is pushed and verified on `origin`.

---

## Stage 1: Connected multi-tree PLEML feature models

**Scope:** Design the connected System 1 PLEML variability graph under
`model-based-product-line-engineering/feature-models/` without breaking the
existing receipt pipeline yet.

### Deliverables

1. Partition System 1 variability cleanly into connected PLEML `#featureTree` definitions.
2. Separate stakeholder vehicle capabilities from internal technical platform and subsystem trees where subsystems vary.
3. Express cross-tree compatibility rules with PLEML `requiresFeatures`, `xorFeatures`, and `impliesFeatures`.
4. Use PLEML proxy features (`externalRepresentation`) only where a tree references an external feature authority.
5. Keep System 2 `engineering_execution_environments.sysml` strictly separate from System 1 trees.
6. Keep DE4SDV `#DerivedVariation` and `#DerivationRule` definitions for derived technical realizations such as adapters.

### Modeling rule

Add a subsystem feature tree only when member products actually vary inside
that subsystem. Pure common core content gets no feature and no empty feature
tree.

### Exit check

- Licensed SysIDE validates all feature models and configurations with zero
  errors.
- Governed scope admission verdicts for the three existing admitted members
  remain unchanged.

---

## Stage 2: PLEML `1.1.1` evaluator, ADR 0027 bindings, and product-model generator

**Scope:** Upgrade the PLE Python toolchain so DE4SDV matches full PLEML `1.1.1`
Clean-Method semantics and implements
[ADR 0027](../architecture-decisions/0027-bind-varying-elements-in-the-feature-models.md).

### Target modules

- `de4sdv/semantic/pleml_configuration.py`
- `de4sdv/semantic/pleml_receipts.py`
- `de4sdv/semantic/pleml_package.py`
- `scripts/run_pleml_configuration_evaluation.py`
- `tools/configure_variant.py`
- `textual-notation-of-model/packages/methods/de4sdv/de4sdv_product_line_derivation.sysml` (pair-binding kernel metadata of ADR 0027)

### Deliverables

1. Lift the single-document evaluation restriction in `pleml_receipts.py` for connected System 1 feature models.
2. Support one-to-many `#FeatureBinding` links so one feature can bind variations across multiple layers.
3. Support `variation requirement`, `variation action`, nested `variation part`, and optional `[0..1]` elements.
4. Implement ADR 0027 element-level `#FeatureBinding` and derived-pair bindings for requirements and subsystems.
5. Emit active element, requirement, and verification-case sets per configuration in the receipt schema.
6. Decouple receipt digest checks from non-variability prose edits in living shared assets.
7. Upgrade `tools/configure_variant.py` to emit unified `@PLEML::FCFGB` product models per `#featureConfiguration`.
8. Emit both requirement-layer and architecture-layer specializations (`:>`), `:>>` variant bindings, and `[1]`/`[0]` optional resolutions.

### Receipt churn guard

Receipts must bind structural variability elements by validated API identity
([ADR 0011](../architecture-decisions/0011-import-reviewed-sysml-baseline-into-api.md))
and hash variability-bearing inputs only. Routine `doc` edits inside living
shared assets must never force unnecessary privileged receipt cuts.

### Exit check

- Unit tests cover multi-tree constraints, one-to-many bindings, requirement and
  action variations, `[0..1]` resolutions, ADR 0027 pair bindings, and
  `@PLEML::FCFGB` generation.
- Existing 17 parity probes and the invalid fixture retain exact verdicts.

---

## Stage 3: Method-in-the-model, deterministic checks, and Semantic MCP

**Scope:** Re-scope DE4SDV's executable method from increment charters to
living `shared-assets/` domains and unified product models.

### Target artifacts

- `textual-notation-of-model/packages/methods/de4sdv/de4sdv_method_process.sysml`
- `textual-notation-of-model/packages/methods/de4sdv/de4sdv_increment_workflow.sysml`
- `textual-notation-of-model/packages/methods/de4sdv/de4sdv_increment_governance.sysml`
- `methodologies/sysmod-sysmlv2/increment-workflow.md`
- `de4sdv/semantic/living_scope.py`, `living_evaluation.py`, `method_checks.py`, `query.py`, `remedies.py`, `mcp_server.py`
- `scripts/method_check.py`

### Deliverables

1. Retain engineering Phases 1 to 10 and View Publication in `DE4SDV_MethodProcess`.
2. Replace `IncrementCharter` and `expectedArtifacts` scoping with domain-root and product-model evaluation scopes.
3. Keep all reusable MBSE/MBPLE check functions in `method_checks.py` and retire charter-only checks.
4. Add model-resident `#MethodCheck` rules for `#FeatureBinding` integrity, `@PLEML::FCFGB` parity, and System 2 isolation.
5. Update `scripts/method_check.py` to evaluate every `shared-assets/` domain and every product model continuously on CI.
6. Keep eight Semantic MCP graph tools intact (`model_status`, `resolve_element`, `inspect_element`, `semantic_neighbors`, `impact`, `trace`, `verification_coverage`, `phase_contract`).
7. Add `domain_status` and `product_status` (keeping `increment_status` during Stage 4 transition), and extend `method_gaps` and `next_obligation` to living scopes.
8. Document the GitHub `INC-*` work-package template, `configuration-management/baselines/` closure format, and product-centric SE→PM readiness contract.

### Transition support

During Stage 4, the conformance runner supports a controlled dual-mode
transition so legacy `packages/features/` domains keep passing until each one
moves into `packages/shared-assets/`. Remove legacy increment-charter mode once
Stage 4 finishes.

### Exit check

- `pytest` passes all method-conformance, kernel-binding, and MCP contract
  tests.
- Continuous Method Check runs deterministically against synthetic
  `shared-assets/` and product-model fixtures.

---

## Stage 4: Forward consolidation of all six domains into `shared-assets/`

**Scope:** Migrate every existing domain out of `packages/features/` in
separate reviewable PRs. Keep every PR focused on one domain.

### Migration checkpoint (2026-12-19)

The E/E network and middleware now have living assets and separate
verification models. The vehicle owns one central computer. Only the S-CORE
reference maps the selected main OS and middleware to the vehicle roles.
The central Linux and zonal Zephyr combination remains a probe, not an
admitted product. The stack and environment catalogues still serve current
projections. Do not remove them before their replacements pass replay.

The [sensing split](../architecture-decisions/0030-adopt-vehicle-reference-logical-and-physical-decomposition.md#sensor-ownership-and-perception-software)
addresses physical ownership only. The remaining work is:

1. Move AEBS and its visualization bench first. The sensing traces still
   use its functional vocabulary and software messages. Separate the bench
   from the vehicle and preserve the canonical AEBS allocation targets.
2. Move both driving realizations and ODD. Compose the ADAS/AD logical
   subsystem and add the vehicle operational and functional views. Keep
   the original campaign verdicts bound to the executed revisions.
3. Move HMI and its verification cases. Check the dependencies on the
   driving configuration before removing the last legacy feature package.
4. Finish the product bindings, including sensor categories and the other
   platform roles. Replace each transitional composite before retiring it.
   Prove the generated products, API and viewer against the final baseline.

At this checkpoint `packages/features/` still contains 24 AEBS, 18 driving,
9 ODD and 9 HMI SysML files. Five are variability configuration files.
The nine generated projections and three hand-authored product composites
are not nine unified product models.

### Consolidation order

Aligned with the amended [ADR 0030](../architecture-decisions/0030-adopt-vehicle-reference-logical-and-physical-decomposition.md):

- **Stage 4a (completed):** Created `shared-assets/vehicle/` roots and moved vehicle sensing into `shared-assets/adas-ad/`.
- **Stage 4b (pilot — E/E vehicle network):** Consolidates `INC-EE-001` and `INC-EE-002` into `shared-assets/ee-vehicle-network/` and `shared-assets/verification/ee_verification.sysml`, retiring `EE-CONFIG-001` and `EE-CONFIG-002`.
- **Step 1A (architecture and evaluator hardening):** Adds structural integration-root detection, un-gates Phase 8 checks, and fixes PLEML `1.1.1` package-level `require` composition and proxy rules. Registers `VEHICLE`/`ADAS`/`PLATFORM` and amends ADR 0030.
- **Step 1B (vehicle layer split and E/E alignment):** Splits `shared-assets/vehicle/` by layer and aligns `ee-vehicle-network/` to package-level `require` composition and `SystemContext`. Verifies exact Automator JSON on CI.
- **Stage 4c (platform software and shared E/E compute):** Splits `SDVPlatformStack` and `VehicleTargetExecutionEnvironment` into `shared-assets/platform-software/` (`#PhysicalSoftwareRealization`) and Level 1 `VehicleEERealization` compute nodes. Adds separate `centralCompute` and `zonalCompute` feature groups and retires middleware Phase 9 wrappers.
- **Stage 4d (ADAS/AD and Level 1 O/F):** Consolidates AEBS, driving, and ODD under `shared-assets/adas-ad/` and composes optional physical sensors under `VehicleEERealization`. Moves the visualization bench to `verification/`, adds Level 1 operational and functional layers, and retires driving and ODD Phase 9 wrappers.
- **Stage 4e (HMI/Cockpit and legacy retirement):** Consolidates `hmi_display_*` into `shared-assets/hmi/` and `shared-assets/verification/hmi_verification.sysml`, retires `HMI-CONFIG-001`, and deletes the empty `packages/features/` tree.

### Rules for every Stage 4 PR

- Keep living assumptions, open gaps, and ISO/IEC/IEEE 42010 view concerns
  inside the consolidated domain package.
- Strip per-increment framing charters, `OutOfScopeItem` lists, and
  `IncrementBaselineDecision` blocks (already anchored in `configuration-management/baselines/` and
  the Stage 0 Git tag).
- Record an explicit refactor-equivalence provenance comment pointing to the
  prior baseline tag and `configuration-management/baselines/bl-*.md` record.
- Never claim fresh runtime test execution on a refactored model until a real
  bench campaign runs on it.
- Update or replace old path-pinned unit tests cleanly within the same domain
  PR.
- Re-render affected SysIDE diagrams (`syside viz`) and verify zero broken
  links.

### Exit check per domain PR

- Licensed SysIDE validation passes with zero errors.
- Continuous Method Check passes for the migrated domain.
- `python scripts/check_repo.py`, `python scripts/check_prose_clarity.py`, and
  focused pytest suites pass.

---

## Stage 5: Unified product models, receipt cut, and cleanup completion

**Scope:** Finish the migration cleanly with zero legacy residue on `main`.

### Deliverables

1. Wire all `#FeatureBinding` and ADR 0027 pair bindings in `feature-models/` to the consolidated `shared-assets/`.
2. Remove legacy increment-charter conformance code and verify zero `packages/features/` files or Phase 9 wrappers remain.
3. Retire legacy `packages/architecture/` files and superseded single-product projections once unified `shared-assets/` bindings take over.
4. Update `ProductModelProjection` documentation in `de4sdv_product_line_derivation.sysml` for multi-root `@PLEML::FCFGB` projections alongside the single receipt cut.
5. Run the privileged PLE authority workflow once on exact head to cut fresh receipts.
6. Regenerate every unified `@PLEML::FCFGB` product model in `product-models/` with `tools/configure_variant.py`.
7. Add the `OnlyRedefinedFeatures` purity check over generated `@PLEML::FCFGB` product models.
8. Update `feature_configurator_data.py` and viewer views to reflect unified product models and domain readiness.
9. Run exact-head Semantic API ingestion and owner-approved production viewer deployment.
10. Cut Git tag `baseline/mbple-pleml-consolidation-complete` and record `configuration-management/baselines/mbple-pleml-consolidation-complete.md`.

### Post-Stage-5 milestone: Kernel `1.0.0` and Sysand release

After Stage 5 closes cleanly, package and release `de4sdv-method-kernel` `1.0.0` via Sysand. Keep the kernel slim and domain-agnostic using structural integration-root detection rather than domain-specific anchors.

### Exit check

- `packages/features/` does not exist on `main`.
- Every `#featureConfiguration` has exactly one up-to-date `@PLEML::FCFGB`
  product model matching its receipt byte-for-byte.
- Continuous Method Check passes across all `shared-assets/` domains and all
  product models with zero blocking findings.
- Semantic API, MCP (`domain_status`, `product_status`, `verification_coverage`),
  and public viewer operate cleanly on the new baseline.

## Rollback and risk control

- The Stage 0 tag `baseline/pre-mbple-consolidation-2026-12` preserves the exact
  pre-refactor model, tests, and evidence state permanently.
- Stage 2 ships behind unit and parity tests before any existing `.sysml`
  package moves.
- Stage 4b (E/E pilot) proves the workflow, Method Check, diagram render, and
  evidence provenance before the remaining three Stage 4 domain PRs run.
- Batch changes within each domain. All three receipts now include shared
  assets. A structural change to a bound source needs fresh licensed
  receipts in that PR, not only at Stage 5. Compare the decisions before
  rebinding. Run replay and the licensed comparison on the final head.
