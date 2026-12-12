# ADR 0029: Adopt living 150% shared assets and full PLEML-based MBPLE

## Status

Accepted

Proposed on 2026-12-07 via PR #663 (`6dde03d6`) and accepted via PR #664
(`995761b1`). This record defines the model-based product line engineering
(MBPLE) cleanup for DE4SDV using PLEML `1.1.1`, living shared assets, unified
product models, and continuous method conformance. It takes effect progressively
through the
[MBPLE and PLEML migration plan](../plans/2026-12-07-mbple-pleml-shared-assets-cleanup.md).

**Terminology note proposed on 2026-12-12.** The RFLP wording in decision 2
describes the scope of one variability graph. It does not name SAF domains
or aspects. For new work, see
[viewpoint selection and decomposition](0030-adopt-vehicle-reference-logical-and-physical-decomposition.md#viewpoint-selection-and-decomposition).

## Context

By baseline `1ff71fdc` (after `BL-EE-002-P11` and `BL-ODD-001-P11`), six
System 1 domains exist under `textual-notation-of-model/packages/features/`:
AEBS, middleware, driving, HMI, E/E vehicle network, and ODD monitoring.
Auditing these slices exposed four structural defects that contradict
ISO/IEC 26580 product-line sharing:

1. **Clone-and-own per increment (variation in time modeled as parallel
   copies).** `INC-EE-001` and `INC-EE-002` pursued one engineering target
   (a simulated zonal E/E architecture), split across increments only to bound
   scope. Because closed increment packages were treated as frozen and charters
   scoped method checks to per-increment `expectedArtifacts`, `INC-EE-002`
   cloned `INC-EE-001` across Phases 1 to 9 under an `EETimed*` prefix instead
   of evolving one shared E/E architecture.
2. **Misleading `packages/features/` naming and System 1/PM conflation.** The
   `features/` directory mixed common core capabilities (which are not features
   under ISO/IEC 26580), living System 1 architecture, reusable verification
   cases, and frozen increment-management records (`IncrementCharter`,
   `OutOfScopeItem`, `IncrementBaselineDecision`). Keeping historical increment
   files inside active SysML roots also blocks refactoring of shared elements.
3. **Fragmented Phase 9 configured products.** Five separate increment packages
   (`DRIVING-CONFIG-002`, `HMI-CONFIG-001`, `EE-CONFIG-001`, `EE-CONFIG-002`,
   and `ODD-CONFIG-001`) each wrapped the same generated
   `DriverAssistanceVisionPilotSCOREReference` projection with duplicated
   aliases and bindings. None composed one unified vehicle product model.
4. **Evaluator and generator gaps against PLEML `1.1.1` and
   [ADR 0027](0027-bind-varying-elements-in-the-feature-models.md).** All 20
   existing `#FeatureBinding` links target flat top-level `variation part`
   declarations on `SDVPlatformStack`. The current evaluator forbids cross-file
   feature-tree dependencies, forces one-to-one feature-group-to-variation
   mappings, ignores `variation requirement`, `variation action`, nested
   variations, and optional `[0..1]` elements, and omits `@PLEML::FCFGB` on
   generated product models.

At the same time, DE4SDV's program-management and systems-engineering (PM–SE)
boundary ([ADR 0017](0017-separate-engineering-authority-from-agent-context.md)
and [ADR 0021](0021-make-model-elements-earn-their-place.md)) requires keeping
live work-package state out of committed SysML while keeping technical
readiness, open gaps, assumptions, and verification coverage queryable in the
Semantic API.

## Decision

1. **Separate variation in time (CM) from variation in space (PLE).**
   - Configuration management (Git commits, immutable `baseline/BL-*` Git tags,
     and Markdown baseline notes under `configuration-management/baselines/`) manages evolution over
     time.
   - PLEML feature models, PLEML feature configurations, and SysML v2
     variability (`variation`/`variant` plus `[0..1]` optional elements) manage
     variation across member products at one baseline.
   - Follow-up engineering increments evolve living shared assets in place. They
     never clone a subsystem into a second prefixed package tree.

2. **Support connected multi-tree PLEML feature models.**
   - Allow multiple connected PLEML `#featureTree` and `#featureModel`
     structures linked by cross-tree `requiresFeatures`, `xorFeatures`, and
     `impliesFeatures` constraints and proxy features (`externalRepresentation`
     / `isAuthoritative`).
   - Support separating stakeholder/vehicle capability variability from internal
     technical/platform and subsystem feature trees where subsystems have real
     internal variability, while keeping one unified variability graph across
     horizontal RFLP layers at a given level.
   - Keep System 2 engineering execution environments in a separate feature
     model, never mixed into System 1 product variability.
   - Lift the single-document evaluation restriction in
     `de4sdv/semantic/pleml_receipts.py` so connected System 1 feature models
     evaluate together as one authority bundle.

3. **Close the PLEML `1.1.1` and ADR 0027 evaluator and generator gaps.**
   - Extend `de4sdv/semantic/pleml_configuration.py` and
     `de4sdv/semantic/pleml_receipts.py` to support:
     - one feature binding multiple variations across layers (one-to-many
       `#FeatureBinding`);
     - multi-layer SysML v2 Clean-Method variability (`variation requirement`,
       `variation action`, nested `variation part`, and optional `[0..1]`
       elements resolved to `[1]` or `[0]`);
     - ADR 0027 element-level `#FeatureBinding` and derived-pair bindings on
       requirements and subsystem elements;
     - deterministic receipt outputs listing active elements, requirements, and
       verification cases per configuration.
   - Keep DE4SDV `#DerivedVariation` and `#DerivationRule` metadata for
     deterministic offline derivation of non-feature technical choices such as
     application-middleware adapters.
   - Upgrade `tools/configure_variant.py` to emit **one unified, read-only
     product model per `#featureConfiguration`** under
     `model-based-product-line-engineering/product-models/`. Each generated
     product model carries `@PLEML::FCFGB`, specializes the 150% shared-asset
     roots, resolves every `variation` (`:>>`) and `[0..1]` multiplicity, and
     replaces per-increment Phase 9 wrappers.
   - Decouple receipt input digests from non-variability documentation edits in
     living shared assets so routine model edits do not force unnecessary
     privileged receipt re-cuts.

4. **Adopt living 150% `shared-assets/` and retire `packages/features/` and
   frozen increment `.sysml` files.**
   - Organize all living System 1 models and reusable System 2 verification
     assets under `textual-notation-of-model/packages/shared-assets/`:
     `vehicle/` (top-level 150% `SDVVehicleSystem` and shared requirements
     roots), `platform-stack/`, `sensing/`, `driving/`, `middleware/`, `hmi/`,
     `ee-vehicle-network/`, `odd/`, and `verification/` (reusable `VC-*`
     verification cases and System 2 testbench architectures).
   - Apply the SysML v2 Clean Method: common core elements carry no feature
     link; alternatives use `variation`/`variant`; optional no-alternative
     elements use `[0..1]` or ADR 0027 `#FeatureBinding`. Keep `#FeatureBinding`
     declarations outside core domain packages so domain architecture stays free
     of feature-model imports.
   - Keep living **Assumptions, Open Gaps, and ISO/IEC/IEEE 42010 Stakeholder
     Concerns** inside `shared-assets/<domain>/` so requirements, architecture
     views, and assurance claims retain machine-readable SysML traceability.
   - Retire `textual-notation-of-model/packages/features/` once all six existing
     domains finish forward consolidation.
   - Remove per-increment work-management boilerplate (`EngineeringIncrement`,
     `IncrementCharter`, `ProblemStatement`, `IncrementEngineeringQuestion`,
     `InScopeItem`, `OutOfScopeItem`, `expectedArtifacts`, and
     `IncrementBaselineDecision`) from live `main` SysML roots.

5. **Anchor active increments in GitHub and closed baselines in Git tags and
   `configuration-management/baselines/`.**
   - Active increments (`INC-*`) live as GitHub Issues and Milestones linked to
     the GitHub project board (`Increment`, `Gate`, `Start date`,
     `Target date`), stating the engineering question, scope, out-of-scope,
     variability impact, target `shared-assets/` paths, and exit criteria.
   - Closed baselines are recorded in concise Markdown records under
     `configuration-management/baselines/BL-*.md` backed by external evidence manifests and an
     immutable Git tag (`baseline/BL-*`).

6. **Preserve and re-scope method-in-the-model, deterministic checks, and
   Semantic MCP.**
   - Keep engineering Phases 1 to 10 (plus View Publication) inside the SysML v2
     method model (`DE4SDV_MethodProcess`, refactored workflow and conformance
     packages) as living architecture layers and model-resident `#MethodCheck`
     rules.
   - Re-scope deterministic checks (`scripts/method_check.py`,
     `de4sdv/semantic/method_checks.py`) from increment-charter scopes to
     **continuous domain-level (`shared-assets/<domain>/`) and product-model
     evaluation** on every pull request. Reuse existing MBSE/MBPLE check
     functions (~85%), retire charter-only checks (~10), and add PLEML binding
     and product-model consistency checks.
   - Keep existing Semantic MCP graph tools (`model_status`, `resolve_element`,
     `inspect_element`, `semantic_neighbors`, `impact`, `trace`,
     `verification_coverage`, `phase_contract`). Upgrade `increment_status` to
     product- and domain-centric readiness (`domain_status` / `product_status`),
     and re-scope `method_gaps` and `next_obligation` to domains and product
     models. This also aligns the SE→PM readiness contract on live product and
     subsystem readiness, open gaps, verification coverage, and PLEML admission.

7. **Refactor all existing domains forward with honest evidence provenance.**
   - Before modifying any model file, create the immutable Git tag
     `baseline/pre-mbple-consolidation-2026-12` at `1ff71fdc` and record
     concise historical baseline pointers in `configuration-management/baselines/` for all seven
     formal closed baselines (`BL-MW-010-P12`, `BL-MW-011-P12`,
     `BL-DRIVING-001-P11`, `BL-DRIVING-002-P11`, `BL-EE-001-P11`,
     `BL-EE-002-P11`, and `BL-ODD-001-P11`) plus the pre-refactor snapshots of
     AEBS (`INC-AEBS-001` to `INC-AEBS-010`) and HMI (`INC-HMI-001`).
   - Consolidate all six existing domains forward into `shared-assets/`,
     starting with E/E (`INC-EE-001` + `INC-EE-002` collapsed as variation in
     time into one living `ee-vehicle-network/` asset) as the end-to-end pilot,
     followed by middleware, driving/AEBS, HMI, ODD, and platform/sensing.
   - Keep every prior `BL-*-P11` runtime verdict strictly bound to its executed
     pre-refactor commit and retained evidence manifest. Consolidated packages
     record explicit refactor-equivalence provenance by inspection and make zero
     fresh runtime execution claims until re-verified.

## Consequences

Benefits:

- **True 150% MBPLE reuse.** Every subsystem has one living SysML v2 model
  aligned with one Product Breakdown Structure, ending per-increment cloning.
- **Full PLEML `1.1.1` parity.** Multi-tree feature models, multi-layer
  variations, `[0..1]` optional elements, and `@PLEML::FCFGB` unified product
  models align DE4SDV with standard MBPLE and PLEML practice.
- **Cleaner PM–SE boundary.** Active work tracking stays in GitHub; living
  technical readiness, assumptions, gaps, verification cases, and product models
  stay queryable in SysML and the Semantic MCP.
- **Lower contributor friction and continuous CI assurance.** Contributors evolve
  living assets directly without authoring 500-line framing files, while
  deterministic method checks guard every domain and product model on every PR.

Costs and risks:

- **Multi-stage refactor scope.** Updating the PLEML evaluator, configurator,
  method checks, MCP tools, guard tests, and all six domains requires a staged
  PR sequence and careful coordination of privileged PLE receipt cuts.
- **Semantic API and MCP transition.** Renaming packages and evolving
  `increment_status` to domain/product readiness changes served `sai-`
  identities and requires a planned Semantic API re-ingestion and viewer update
  at Stage 5.
- **Temporary dual-state window.** During Stage 4, migrated domains live under
  `shared-assets/` while unmigrated domains remain under `features/` until the
  final domain completes.

## Non-decisions

This ADR does not:

- change the governed planned-member portfolio or admit VisionPilot, AutoE2E,
  zonal E/E, or ODD monitoring under [ADR 0014](0014-ratify-initial-aebs-product-line-scope.md)
  (portfolio admission remains a separate scope decision);
- rewrite Git commit history or alter retained pre-refactor evidence artifacts;
- re-execute runtime verification campaigns as part of model consolidation;
- adopt a native SysML v2 constraint solver for PLEML expressions; or
- make any safety, compliance, certification, or homologation claim.

## Links

- [MBPLE and PLEML migration plan](../plans/2026-12-07-mbple-pleml-shared-assets-cleanup.md)
- [ADR 0004: Adopt ASELCM three-system framing](0004-adopt-aselcm-three-system-framing.md)
- [ADR 0011: Import the reviewed SysML baseline into the API](0011-import-reviewed-sysml-baseline-into-api.md)
- [ADR 0014: Ratify the initial AEBS product-line scope](0014-ratify-initial-aebs-product-line-scope.md)
- [ADR 0017: Separate engineering authority from agent context](0017-separate-engineering-authority-from-agent-context.md)
- [ADR 0019: Specify the deterministic method-conformance subsystem](0019-specify-deterministic-method-conformance-subsystem.md)
- [ADR 0021: Model elements earn their place](0021-make-model-elements-earn-their-place.md)
- [ADR 0022: Adopt PLEML as the product-line authority](0022-adopt-pleml-as-product-line-authority.md)
- [ADR 0027: Bind varying elements to features in the feature models](0027-bind-varying-elements-in-the-feature-models.md)
- [ADR 0028: Slim the method kernel to normative structural discovery](0028-slim-method-kernel-to-normative-structural-discovery.md)
