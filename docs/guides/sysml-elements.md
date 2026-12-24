# Reading the DE4SDV SysML v2 model

DE4SDV expresses its systems model in SysML v2 textual notation. The model is
not a diagram collection; the `.sysml` files are the source of truth. The
diagrams you see in the model viewer are rendered *from* the declared views.

This guide explains, on a high level, the element kinds DE4SDV uses and why
it uses them. It is organized by what the elements *do*, from framing an
increment to recording evidence. As a result, you can open any `.sysml` file
under `textual-notation-of-model/packages/` and read it with context.

The examples below use real elements from the AEBS and middleware feature
packages. Element names follow the same pattern across both pilots.

## The package structure

Every increment produces one or more **packages** (files) that live under
`textual-notation-of-model/packages/`:

- `methods/de4sdv/` — reusable DE4SDV method definitions (increment types,
  requirement-candidate types, product-line semantics, stakeholders,
  process phases, viewpoints).
- `methods/saf/` — the GfSE SAF viewpoint and concern definitions DE4SDV
  uses.
- `architecture/` — platform-stack and execution-environment definitions
  shared across features.
- `shared-assets/` — the living shared-asset domains (`adas-ad/`,
  `ee-vehicle-network/`, `hmi/`, `platform-software/`, `vehicle/`, and `verification/`),
  one file per architectural level or concern (`platform_software_needs_requirements.sysml`,
  `platform_software_verification.sysml`, ...).
- `features/` — the remaining increment slices (`driving/`, `hmi/`,
  and `odd/`; historical middleware slices are archived at
  `baseline/pre-mbple-consolidation-2026-12`).

For AEBS, start with the [vehicle functions and software](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md).
The [verification views](../../textual-notation-of-model/packages/shared-assets/verification/VIEWS.md)
show the simulation deployment, its host and its evidence. The candidate runs
beside a simulator on the bench. That arrangement does not put the simulator
or the engineering host in the vehicle.

In the [simulation deployment](../../textual-notation-of-model/packages/shared-assets/verification/aebs_simulation_deployment.sysml),
use `aebsSimulationPhysicalInternalExchangeView` to inspect the candidate's
port connections. Follow the `flow` statements for direction and payload.
For example, the gate sends gear back to the handler and the initial command
back to the stop operator. Use `aebsSimulationPhysicalContextExchangeView`
for the separate exchanges with the simulator and evidence collector.

Packages import only what they need (`private import`) and define their own
element names. **Why:** a contributor can review one slice (one engineering
question) without reading the whole model. The package boundary keeps naming
collisions and unintended coupling out.

## The increment shell (every file starts here)

Every slice begins with an occurrence that names the increment and its scope:

```sysml
occurrence incMW007 : EngineeringIncrement {
  doc /* INC-MW-007: middleware integration logical architecture. */
}
```

- `incMW007` is the name of an existing increment usage and stays. A new
  increment declares its own occurrence definition specializing
  `EngineeringIncrement` and an occurrence usage typed by that definition. Give
  the usage a descriptive lowerCamelCase name and set its `INC-…` identity as
  the declared short name. For example, write
  `occurrence def SensorDiagnosticsIncrement :> EngineeringIncrement;` and
  `occurrence <'INC-EXAMPLE-001'> sensorDiagnosticsIncrement : SensorDiagnosticsIncrement;`.
  See the [naming conventions](../naming/naming-conventions.md), §8, and the
  [increment workflow](../../methodologies/sysmod-sysmlv2/increment-workflow.md).
- `EngineeringIncrement` (defined in `de4sdv_increment_governance.sysml`) is
  the bounded work episode that the slice serves. Declare phases in the
  increment charter (`applicablePhases`), not in increment subtypes.
- `doc /* ... */` blocks carry the rationale and identifier (INC-…), which
  is how the model keeps traceability to the increment workflow.
- Framing files additionally use `ProblemStatement` requirements plus
  `IncrementScope`, `IncrementEngineeringQuestion`, and
  `IncrementLifecycleDecision` items. Declare trace obligations with an
  `IncrementTraceObligations` or `IncrementCharter` item (the increment and its
  applicable phases). Native relationships carry the traces themselves. The
  former `IncrementTraceabilityShell` string shell is retired (see
  [W6 transition record](https://github.com/de4sdv/DE4SDV/blob/release-2026-10-11/docs/method-conformance/o4/w6-transition-record.md)).

**Why:** every slice answers one engineering question and says so in the
model itself — the file is self-describing for reviewers and for the viewer.

## Concerns, viewpoints, and views

DE4SDV works viewpoint-first:

```sysml
concern argumentationAssuranceConcern : ArgumentationAssuranceConcern {
  stakeholder systemsEngineer : SystemsEngineer;
  stakeholder verificationEngineer : VerificationEngineer;
}

view middlewareVerificationAssuranceView {
  viewpoint selectedArgumentationAssuranceViewpoint : ArgumentationAssuranceViewpoint {
    frame argumentationAssuranceConcern;
  }
  expose mw010ReferenceContractClaim;
  expose signalTranslationArgument010;
  ...
  render asTreeDiagram;
}
```

- **`concern`** — a topic of interest for named stakeholders (from
  `DE4SDV_Stakeholders` and the SAF packages).
- **`viewpoint`** — the convention that frames the concern; DE4SDV uses GfSE
  SAF viewpoints plus DE4SDV method-governance viewpoints (increment
  framing, product-line classification, regulatory scope).
- **`view`** — the scoped selection of elements that answers the concern.
  `expose` lists exactly what the view shows; `render` picks the expression
  (tree, interconnection diagram, table, matrix).

**Why:** views keep the model reviewable and scoped. A view answers a
stakeholder question; it is not a dump of a package. Because `expose` lists
elements explicitly, a view can never silently include elements the model
does not declare. Diagrams in the viewer are SysIDE renders of these views —
if a renderer omits a relationship, the model remains authoritative.

## Needs and requirements

Needs and requirements are modeled as **requirement candidates** — a
DE4SDV-owned hierarchy that specializes the SYSMOD seam:

```sysml
requirement def MiddlewareHealthMonitoringRequirement :> FunctionalRequirementCandidate;

requirement reqMonitorMiddlewareHealth : MiddlewareHealthMonitoringRequirement {
  doc /* REQ-MW-004 draft design-input requirement. */
  subject memberProduct : ProductLineMemberProduct;
  require constraint statement { language "English" /* Each SDV product-line
    member product shall monitor the health of the selected middleware
    integration boundary ... */ }
}
```

- `requirement def` declares the type. The lowercase `requirement` usage
  declares a concrete requirement with an ID (`REQ-MW-…`), a `subject`
  (what it constrains), and a verifiable `require constraint statement`.
- Candidate kinds distinguish functional, safety-constraint,
  product-line-constraint, traceability-constraint, and
  evidence-contract-traceability requirements, so reviewers can see the
  *kind* of obligation at a glance.
- Stakeholder **needs** stay distinct from design-input requirements
  (`platform_software_needs_requirements.sysml`, `aebs-needs-requirements` docs)
  — needs are not requirements.

**Why:** separating needs from requirements and typing the requirement kind
make the trace chain reviewable. A safety-constraint candidate cannot be
mistaken for a functional requirement. A draft candidate is visibly a draft.

## Architecture elements: parts, ports, items, connections

Functional, logical, and physical slices share the same structural
vocabulary:

```sysml
part def MiddlewareIntegrationVandVBench {
  part system1MemberProduct : MiddlewareAutowareAAOSSDVConfiguredMember;
  part system2TestEnvironment : AOSPAAOSBuildRuntimeEnvironment;
  attribute scenario : MiddlewareScenarioIdentity;
}

port def SignalAccessApplicationPort {
  in item signalRequest : VehicleSignalAccessRequest;
  out item signalResponse : VehicleSignalAccessResponse;
}
```

- **`part def` / `part`** — the type/usage split: a definition declares the
  structure once; usages place it in a context.
- **`port def`** with typed `in`/`out` **`item`** — interfaces are explicit.
  A port says *which* item flows in and out. The item type carries the
  semantics (`VehicleSignalAccessRequest`, `HealthForwardingStatus`, ...).
- **`attribute`** — typed properties such as scenario identity or timing.
- **`enum def`** — closed vocabularies (`MiddlewareScenarioIdentity`,
  `MiddlewareEvidenceOutcome`).
- **`dependency`** — trace links between elements (see below).
- Functional slices add `action`/flow definitions and state definitions for
  behavior. Allocation from functions to logical elements uses explicit
  dependencies or metadata, never a diagram annotation.

**Why:** type/usage separation and typed ports make architecture composable
across product-line variants. The same `MiddlewareIntegrationVandVBench`
definition is reused by six verification cases with only the `scenario`
attribute changing. Interfaces are checkable by tools and humans alike.

## Variability and configuration

Product-line slices assemble **configured members** from shared assets:

```sysml
part def MiddlewareAutowareAAOSSDVConfiguredMember :> DE4SDV_AEBSProductLineScope::AAOSIntegratedAutowareAEBSReferenceMember {
  part platformStack : MiddlewareAutowareAAOSSDVReference;
  part middlewareBoundary : AAOSSDVIntegrationSoftwareRealization;
  binding adapterBoundToDerivedAdapter
    bind middlewareBoundary.adapter = platformStack.applicationMiddlewareAdapter;
  binding aaosSdvBoundaryBoundToGuestMiddleware
    bind middlewareBoundary.aaosSdvBoundary = platformStack.guestMiddleware;
  binding platformSoftwareBoundToGuestOperatingSystem
    bind middlewareBoundary.aaosSdvBoundary.platformSoftware = platformStack.guestOSPlatform;
}

part configuredMember : MiddlewareAutowareAAOSSDVConfiguredMember {
  doc /* MW-CONFIG-001. Configuration evidence only. ... */
}
```

- A configured member specializes its member decision in the governed
  product-line scope (here `AAOSIntegratedAutowareAEBSReferenceMember`, a
  `ProductLineMemberProduct`). It types its platform stack by the projection
  generated from its configuration. `variation`/`variant` memberships and
  `:>>` selections express *what varies* — see `de4sdv_product_line.sysml`
  and `model-based-product-line-engineering/`.
- A configured member should have **one instance and one owner per platform
  layer**. The platform stack owns its layers. Another asset that needs a
  layer declares it as a `ref part`. `AAOSSDVIntegrationSoftwareRealization`
  does so for the adapter and the AAOS SDV boundary, and `SDVCoreBoundary`
  for its platform software. A `binding` in the configured member then makes
  each reference the same thing as the layer of the stack. A binding end can
  be a feature chain (`middlewareBoundary.aaosSdvBoundary.platformSoftware`).
  Declare `ref` in the definition that does not own the part. A `ref` on a
  redefinition (`ref part :>> x`) does not remove the composite semantics of
  `x`.
- `tests/test_platform_software_score_invariants.py` guards single-owner
  platform-layer composition across the five validated model roots (excluding
  fixtures). Every `SDVCoreBoundary` or `SDVPlatformSoftwareBoundary` usage
  stays a `ref`, specializations included. Redefinitions and subsets of
  `aaosSdvBoundary` or `platformSoftware` stay `ref` too. The guard also walks
  `MiddlewareAutowareAAOSSDVConfiguredMember`,
  `MiddlewareAutowareSCOREConfiguredProduct`, and their specializations.
  Shared layers stay composed only inside `platformStack`, outside one named
  `SdvIviCfGuestTarget` test-article exception.
- A characteristic is a **feature** only when it distinguishes one member
  product from another; otherwise it is common. Phase 3 records only the
  feature candidates (`ProductLineFeatureCandidate`) an increment adds, the
  feature-model delta; core elements are common by default and get no
  record. Phase 9 assembles configurations.
- `DeferredProductLineScope` parts (with `GAP-…` doc IDs) record what is
  *not yet* decided — out-of-scope and deferred choices stay visible instead
  of being silently assumed.

**Why:** configuration evidence is not runtime proof. The doc comment on
`configuredMember` says exactly that — this is how the model prevents
"configuration exists" from being read as "the product works".

## Verification, evidence, and verdicts

The [shared verification models](../../textual-notation-of-model/packages/shared-assets/verification/VIEWS.md)
keep the bench and its evidence contracts separate from the vehicle. The
[AEBS scenario manifest](../../textual-notation-of-model/packages/shared-assets/verification/scenario-manifest.json)
identifies the cases in `aebs_evidence.sysml` and `aebs_*_verification.sysml`.
The model records the test design. Only the recorded run supports its verdict.
The pattern, in order:

1. **Observation items** — `item def` types that capture what was observed
   (`VehicleSpeedTranslationObservation` with input/expected/observed
   values, `MiddlewareLifecycleObservation` with transition flags, ...).
2. **Retained evidence** — `RetainedMiddlewareEvidence` binds raw
   observations to identities and a **claim boundary**. It records
   configuration, execution environment, contract, raw artifact, independent
   observer, and a `disposition`
   (planned / observed-bounded / partial / blocked / accepted / rejected).
3. **Evaluation** — `ReplayedMiddlewareEvaluation` turns retained
   evidence into a scenario-scoped evaluation with an `outcome`
   (`passBoundedVerification`, `passBoundedValidation`, `failObservedBehavior`,
   `inconclusiveMissingEvidence`, `blockedTargetRuntime`, `errorEvidence`).
4. **Outcome → verdict** — `MapEvidenceOutcomeToVerdict` (`calc def`) maps
   the outcome enum to `VerdictKind` (`pass` / `fail` / `error` /
   `inconclusive`). `VerdictKind` comes from the SysML v2 standard library.
   Blocked or missing evidence can never map to `pass`.
5. **The V&V bench** — `MiddlewareIntegrationVandVBench` pairs the
   **System 1 configured member under evaluation** with the **System 2 test
   environment**. It also carries the scenario identity. This makes explicit
   *what is being evaluated* and *in what environment* — the two are never
   conflated.
6. **Acceptance criteria** — `requirement` usages (`AC-MW-010-…`) carry a
   `subject bench` and a `require constraint`. They state the verifiable
   conditions the verification objectives check.
7. **Verification cases** — `verification def`/`verification` declares a
   `subject` bench and `objective`s that `verify` acceptance criteria. It runs
   the three-action pipeline `collectData → processData → evaluateData`.
   Standard-library `@VerificationMethod{ kind = (test, inspect, analyze) }`
   annotations mark the actions. A `verificationSystem` part `perform`s the
   cases.
8. **Evidence artifacts** — items typed by `ExecutionEnvironmentEvidenceArtifact`
   from `packages/architecture/execution_environments.sysml`. Each item carries
   orthogonal `maturity` (`ExecutionEnvironmentEvidenceMaturity`) and `method`
   (`ExecutionEnvironmentEvidenceMethod`) attributes. A planned artifact is
   visibly marked `planned`. Its doc comment names the evidence path and its
   limits (`boundedAAOSBootBaseline010`).
9. **Gaps** — `DeferredProductLineScope` parts (`GAP-MW-025..028`) record
   exactly which evidence does not exist yet.

**Why:** the whole chain exists to make one discipline mechanical: **a
verdict is only as strong as its evidence.** **The model says which
environment, which contract, and which claim boundary that evidence belongs
to.** `planned` or `blocked` can never render as a runtime pass, and every gap
is a named element that stays visible until closed.

### Claims, arguments, and counter-claims

On top of the verdict chain, assurance slices add an argumentation layer
(framed by the SAF Argumentation Assurance viewpoint):

- **`MiddlewareClaim`** — what the configured member is asserted to
  realize, bounded by a `claimBoundary` (`CLM-MW-010-01`).
- **`MiddlewareAssuranceArgument`** — one argument per verification dimension
  (`AGT-MW-010-…`), each supported by verification cases and evidence via
  `dependency` links (`claimSupportedBy*`, `*ReinforcesArgument`).
- **`MiddlewareCounterClaim`** — explicit bounds on the claim where
  evidence is missing (`CCM-MW-010-…`), each traced to its gap.

At `baseline/pre-mbple-consolidation-2026-12`, two assurance views published
the positive and challenge slices; the living verification table view now
lives in `platform_software_verification.sysml`
(`platformSoftwareVerificationCasesView`). **Why:**
DE4SDV does not hide weaknesses. Counter-claims and gaps are first-class
model elements precisely so an assurance argument shows what is *not* yet
established, not just what is.

**Current convention (INC-AEBS-010 onwards).** Success criteria are part
of the requirement, and claims, arguments and counter-claims are not
requirements:

- A design-input requirement states its success criteria in its
  `successCriteria` attribute (INCOSE A6; owner decision 2026-10-10),
  worded as "Met when …". They
  record the expected result and add no obligation of their own. A
  requirement without success criteria is listed in a recorded gap.
- Each verification case verifies the requirements whose success criteria
  it checks. It binds each requirement's subject to the bench part under
  test (`verify reqEvidenceCorrelation { subject visualizationTestSystem =
  verifiedBench.system2Instrument; }`).
- The evidence-integrity rule that bounds every case's verdict is an
  obligation of the shared evidence record (`RetainedVisualizationEvidence`),
  not an attribute of a requirement. This home was chosen during the
  INC-AEBS-010 walk and is open to owner review.
- Claims, arguments, and counter-claims are items specializing the kernel
  `AssuranceClaim`, `AssuranceArgument`, and `AssuranceCounterClaim`
  (`DE4SDV_AssuranceVocabulary`). They stay outside the requirement lineage.

The pre-consolidation closure records of INC-MW-010 and INC-MW-011 stay
archived at `baseline/pre-mbple-consolidation-2026-12`. The consolidated living
verification slice in `shared-assets/verification/platform_software_verification.sysml`
follows the current convention for all nineteen cases (`VC-MW-001..008`,
`VC-MW-011..021`). Each requirement has one verification case with a short-name
ID (`verification <'VC-MW-011'> referenceVehicleSpeedDeliveryVerification`).
Each case binds the requirement's subject to its configured bench realization,
and `ReceiptBoundMiddlewareEvidence` specializes `RetainedMiddlewareEvidence`
with `receiptSha256`. `tests/test_shared_assets_platform_software.py` guards
the consolidated slices.

## Trace links

Traceability is expressed as **`dependency` usages** in the SysML model —
not in YAML, not in prose:

```sysml
dependency startupValidationToDiscoveryRequirement
  from acceptanceCriterion010VehicleStartup
  to reqProvideServiceDiscovery;
```

Every phase traces to the prior phase's accepted elements (acceptance
criteria → requirements → needs → context). Verification and evidence trace
to the configured member, physical boundary, signal mapping, contract, and
execution environment. Pilot YAML files only *index* these dependency names;
they never replace them. **Why:** the trace chain lives in the artifact that
can be validated, queried, and rendered. Reviewers can check "what traces to
what" in a PR instead of trusting prose claims.

## Element kinds at a glance

| Kind | Used for | Example |
|---|---|---|
| `package` | one reviewable slice | `DE4SDV_PlatformSoftwareNeedsRequirements` |
| `part def` / `part` | structure, types and usages | `MiddlewareIntegrationVandVBench` |
| `port def` | typed interface with `in`/`out` items | `SignalAccessApplicationPort` |
| `item def` | exchanged or observed information | `VehicleSpeedTranslationObservation` |
| `enum def` | closed vocabularies | `MiddlewareEvidenceOutcome` |
| `requirement def` / `requirement` | needs and verifiable obligations | `reqMonitorMiddlewareHealth` |
| `verification` (def/usage) | verification/validation cases | `platformSignalAccessVerification` |
| `calc def` | deterministic mappings (outcome → verdict) | `MapEvidenceOutcomeToVerdict` |
| `concern` / `viewpoint` / `view` | scoped stakeholder-facing expressions | `platformSoftwareVerificationCasesView` |
| `dependency` | trace links across the chain | `startupValidationToDiscoveryRequirement` |
| `doc /* */` | rationale, IDs, and explicit limits | `GAP-MW-025`, `MW-CONFIG-001` |

## What comes from the standard library

Some types are not defined in DE4SDV files. `VerdictKind`, `VerificationMethod`
(annotation kind), `Views`, and `ScalarValues` come from the SysML v2
standard library in the pinned modeling environment. DE4SDV types always
specialize DE4SDV-owned seams so upstream libraries stay behind controlled
boundaries. Those seams are `DE4SDV_RequirementsKernel`,
`DE4SDV_IncrementGovernance`, `DE4SDV_AssuranceVocabulary`,
`DE4SDV_ProductLine`, and `packages/architecture/execution_environments.sysml`.
See
[`methodologies/sysmod-sysmlv2/de4sdv-tailoring.md`](../../methodologies/sysmod-sysmlv2/de4sdv-tailoring.md).
[`methodologies/sysmod-sysmlv2/de4sdv-tailoring.md`](../../methodologies/sysmod-sysmlv2/de4sdv-tailoring.md).

## Where this fits

- The **increment workflow** ([`methodologies/sysmod-sysmlv2/increment-workflow.md`](../../methodologies/sysmod-sysmlv2/increment-workflow.md))
  explains when each slice is produced.
- The **phase-to-artifact map** ([`methodologies/sysmod-sysmlv2/process-mapping.md`](../../methodologies/sysmod-sysmlv2/process-mapping.md#phase-to-artifact-map))
  names the files per phase.
- The **viewpoint map** ([`methodologies/sysmod-sysmlv2/saf-viewpoint-map.md`](../../methodologies/sysmod-sysmlv2/saf-viewpoint-map.md))
  explains which viewpoints frame which concerns.
