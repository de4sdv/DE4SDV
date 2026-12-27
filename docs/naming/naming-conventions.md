# DE4SDV Naming Conventions

This document is the authoritative repository-wide convention for DE4SDV
naming, identifiers, and lifecycle terminology. It defines how canonical
semantic names, lifecycle identities, abbreviations, and artifact names are
chosen and enforced. A contributor should be able to read
`INC-AEBS-010`, `REQ-AEBS-014`, `N-AEBS-009`, `REQ-AEBS-S2-001`, `AC-MW-010-02`,
`E-MW-011`, `EVID-AEBS-001`, `BL-MW-010`, `VC-MW-010-01`, `GAP-MW-022`,
`SC-AEBS-010-01`, and `SRC-UNECE-R152` without reverse-engineering the
repository.

Normative language: **must** = enforced or review-blocking; **should** =
default with documented exceptions; **may** = contributor choice.

## 1. Increment, phase, and record identities

These three concepts are distinct and must not be conflated:

- **Engineering increment** — one bounded engineering question or change
  (`INC-<SUBJECT>-<SEQ>`). Under
  [ADR 0029](../architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md),
  active increments are tracked as GitHub Issues and Milestones over living
  shared assets (`textual-notation-of-model/packages/shared-assets/`). Legacy
  slices under `packages/features/` keep their historical Phase 0 and Phase 11
  records until migrated into `packages/shared-assets/`. Do not treat phases as
  separate increments.
- **Phase** — one engineering step inside the DE4SDV method. Phases 1 to 5
  cover concern framing, operational context, capability and feature semantics,
  needs, and requirements. Phases 6 to 10 cover functional architecture,
  logical architecture, physical and software realization, variability and
  configuration, and V&V and evidence. Legacy increments also carried Phase 0
  (increment framing) and Phase 11 (baseline). Under ADR 0029, those move to
  GitHub Issues and `configuration-management/baselines/`. Phases never receive
  their own identifiers and never name enduring model partitions.
- **Record** — an identity-bearing artifact tied to a specific increment,
  verification activity, runtime, configuration, or decision: evidence
  records, acceptance criteria, baselines, configured product projections,
  retained campaigns. Records keep stable lifecycle identities.

## 2. Canonical semantic names vs lifecycle identities

Use **semantic names for reusable/canonical concepts** and **lifecycle
identifiers only for records whose identity actually depends on the lifecycle
event**.

Canonical semantic names name the enduring engineering concern:

- `aebs_operational_context.sysml`
- `aebs_requirements.sysml`
- `aebs_logical_architecture.sysml`
- `middleware_requirements.sysml`
- `middleware_logical_architecture.sysml`
- `DE4SDV_AEBSLogicalArchitecture`
- `DE4SDV_MiddlewareLogicalArchitecture`

Identity-bearing names are legitimate when the artifact intentionally is that
exact lifecycle record:

- evidence slices of a bounded increment (`DE4SDV_Middleware010VerificationEvidence`,
  the immutable closure record of INC-MW-010);
- an evidence record tied to a specific evidence ID (`E-MW-011`);
- an exact configuration projection for one increment;
- a baseline identity (`BL-MW-010`);
- a verification slice that realizes a specific increment's acceptance criteria.

Avoid lifecycle numbers in reusable definitions
(`EvidenceOutcome009H`, `ScenarioIdentity009F`, `BicycleTargetBench009H`,
`DE4SDV_AEBS010VisualizationLogicalArchitecture`) unless the definition
intentionally exists only as an immutable representation of that exact
lifecycle record. Historical 009-series verification slices retain their
increment-suffixed declarations because they are the immutable evidence
records of those increments. Do not copy that pattern into new canonical work.

The same rule covers **system-role shorthand**. When a package or owning
definition already establishes the System 1 / System 2 role, locally declared
names must not embed `S2`/`s2` shorthand. For example,
`DE4SDV_AEBSVisualizationVerificationEvidence` is, by its package and doc
contract, the System 2 read-only AEBS visualization test system's evidence
slice. Inside such a package, avoid forms such as `VisualizationVandVBenchS2`
or `s2VisualizationInstrumentationClaim`.

If the remaining name is already descriptive, drop the shorthand (for example,
`VisualizationAcceptanceCriterion`). If the remainder would be generic or could
shadow an imported declaration, add the concern qualifier instead
(`verificationSystem` → `visualizationVerificationSystem`,
`argumentationAssuranceConcern` →
`visualizationArgumentationAssuranceConcern`).

This is a **name-only rule**. Hyphenated trace IDs (`EVID-AEBS-S2-001`,
`AC-AEBS-S2-004`) are registered identity records and keep the `S2` namespace
(same status as `MW` in §3). Doc prose that must state the system role
explicitly ("System 1 subject / System 2 instrumentation") keeps spelling the
role out. The role semantics never move — only the redundant shorthand in the
identifier goes.

### Dependency declarations

Active canonical dependencies use semantic source/target concern names,
not compact trace-number stems such as `req001`, `reqS2001`, `s2002`, or
`need001`. For example, `reqSourceFidelityDerivedFromLiveVisualizationOnAAOS`
is a declaration name; its requirement and need IDs remain separate stable
records. Renames are scoped by owning file/package, never by an ambiguous
repository-wide bare-name substitution.

The naming gate inspects declaration names (including `dependency`) across
active project-owned package, product-model, and product-line scoping roots.
It rejects compact trace-number stems, redundant role shorthand (including
numeric continuations), and adjacent redundant `SDV` + `Vehicle` tokens. It
preserves technology tokens such as `ROS2` and `PointCloud2`, explicit
architectural roles, and lifecycle record identities.
Upstream libraries, snapshots and synthetic fixtures are excluded. This is
lexical naming lint over ASCII and single-quoted declaration names, not a
SysML semantic parser or a claim that every naming policy is machine-proven.
Comments and double-quoted literals are not declaration names.

## 3. Abbreviation policy

### Established domain/technology acronyms (keep)

These are natural engineering terms and must not be expanded for style:

- **Vehicle and software:** AEBS, ADAS, SDV, AAOS, ROS 2 (identifier syntax: `ROS2`), AUTOSAR, ECU, E/E (identifier syntax: `EE`).
- **Operational domain and signals:** ODD, OD, COD, VSS.
- **Simulation, V&V, and regulation:** FMI, FMU, SSP, HIL, SIL, MIL, V&V (prose), UNECE.

### Project-local shorthand (avoid in canonical semantic names)

| Avoid | Use instead |
|---|---|
| `mw` / `MW` | `middleware` / `Middleware` |
| `reqs` | `requirements` |
| `cfg` | `configuration` |
| `viz` | `visualization` |
| `arch` | `architecture` |
| `ver` | `verification` |
| `SDVVehicle` / `VehicleSDV` / `sdv_vehicle` | `Vehicle` / `vehicle` (never combine `SDV` and `Vehicle`, because `SDV` already expands to Software-Defined Vehicle) |
| `S1` / `S2` embedded role shorthand | Omit when the owning package/definition already establishes the role. Add a concern qualifier when the remainder would be generic. Preserve registered trace IDs and technology names such as `ROS2`. Explicit role names such as `system2Instrumentation` remain valid when needed to distinguish architectural roles. |

`MW` as a **registered subject-namespace code** (see §6) remains valid inside
governed trace IDs (`E-MW-011`, `BL-MW-010`, legacy `REQ-MW-001`). It is not
valid in new filenames, package names, or type names. Never perform a blind
`MW → Middleware` replacement: `MW` occurs inside stable evidence IDs and
registered trace-ID namespaces.

## 4. Identifier grammar

```text
<TYPE>-<SUBJECT>-<SEQUENCE>[-<SUBSEQUENCE>]

TYPE      registered prefix from the identifier-prefix registry (§5)
SUBJECT   registered subject-namespace code from §6; a System 2 sub-series
          adds its role segment here (REQ-AEBS-S2-001)
SEQUENCE  zero-padded integer, monotonic per (TYPE, SUBJECT) family; a new
          need, requirement, verification-case or function ID takes the
          family's next free number, never an increment's number
SUBSEQUENCE  optional letter or nested segment (009A..009I, BL-MW-010-P12);
          a new need, requirement, verification-case or function ID has none
```

Rules:

- Prefixes and subject codes come only from the registries below. A newcomer
  must never guess whether `E` means Evidence, Element, Event, or Error. `E`
  is therefore a retired grammar retained only as grandfathered identities
  (§5.1), and `EVID` is the readable form. Likewise, `N` is retired, and `NEED`
  is the readable form for new need IDs.
- Sequence numbers are never renumbered or reused. Superseded IDs keep their
  identity; new work allocates the next free number.
- New needs, requirements, verification cases, and functions carry no increment
  number (owner decision D15, 2026-10-15). `REQ-AEBS-015` and `VC-AEBS-S2-007`
  show the form; existing IDs such as `VC-MW-010-01` are grandfathered and
  stay. The increment an element was authored in is provenance — it lives in
  the element's doc and in the pilot record, not in the ID. Increment-bound
  records (evidence, baselines, closure records) keep the number, as §2 allows.
- Before allocating any ID, sweep all existing IDs across every `.sysml`,
  YAML, and implementation `increments.yaml` source (this is enforced by
  guard tests, not by memory). Sub-sequences (009A..009I) and per-phase series
  consume ranges.
- System 2 (engineering/assurance) sub-series use a role segment, e.g.
  `REQ-AEBS-S2-001` — System 2 requirement, subject AEBS.

## 5. Identifier-prefix registry

Every registered family carries exactly one classification:

- **CANONICAL** — the grammar is readable and owned; new identities may use
  it.
- **EXTERNAL** — domain/standard identity owned outside DE4SDV; registered
  only so it is never mistaken for a project ID.
- **GRANDFATHERED** — a legacy grammar that is readable-but-superseded or
  externally referenced. Only the exact enumerated identities remain valid
  (§5.1), and creating sibling identities under the retired grammar fails the
  naming check deterministically. Grandfathering is never a license to extend
  the legacy pattern.
- **RETIRED→MIGRATE** — internal, unbound, and still cheap to change; the
  migration manifest lists the rename. (No family currently sits here; the
  class exists so future findings have a declared path.)

Two registry groups exist. **Strict prefixes** form `<TYPE>-<SUBJECT>-<SEQ>`
trace IDs whose subject must be registered (§6). **Free-form prefixes** are
registered codes whose remainder is a meaningful free-form name (role names,
index entries, catalog records, bench identities, standard anchors). They are
documented here so a newcomer never has to guess, but their segments are not
syntax-validated.

### Strict prefixes (`<TYPE>-<SUBJECT>-<SEQ>[-<SUBSEQ>]`)

| Code | Meaning | Artifact/entity type | Example | Class / new IDs |
|---|---|---|---|---|
| `INC` | Engineering increment | Increment charter/parts | `INC-AEBS-010` | CANONICAL |
| `REQ` | Requirement | Design-input requirement | `REQ-AEBS-014` | CANONICAL |
| `NEED` | Stakeholder need (readable form) | Stakeholder need usage | `NEED-MW-001` | CANONICAL — use for new need IDs |
| `N` | Stakeholder need (legacy spelling) | Stakeholder need usage | `N-AEBS-009` | GRANDFATHERED (§5.1) — use `NEED` |
| `AC` | Acceptance criterion (historical) | Criterion on a verification case | `AC-MW-010-02` | GRANDFATHERED (§5.1) — no new AC IDs; a requirement states its success criteria |
| `VC` | Verification case | Verification activity | `VC-MW-010-01` | CANONICAL |
| `EVID` | Evidence | Retained evidence record | `EVID-AEBS-001` | CANONICAL |
| `E` | Evidence (retired spelling) | Retained evidence record | `E-MW-011` | GRANDFATHERED (§5.1) — use `EVID` |
| `GAP` | Gap | Deferred scope / open gap | `GAP-MW-022` | CANONICAL |
| `BL` | Baseline | Baseline decision record | `BL-MW-010-P12` | CANONICAL |
| `SC` | Validation scenario | Bounded validation scenario | `SC-AEBS-010-01` | CANONICAL |

`VC-MW-010-01` is a grandfathered form: a new `VC` ID takes its family's
next free number and no increment segment (§4). `FUNC` is a free-form prefix
(below) whose segments the checker does not validate. A new function ID follows
§4 all the same: `FUNC-AEBS-008`, the family's next free number, with no
increment number.

### 5.1 Grandfathered legacy identities (closed sets)

The retired grammars below are enforced **deterministically**:
`scripts/check_naming.py` keeps the exact identity sets as allowlists. An
enumerated identity remains valid wherever it is referenced; any sibling
spelling (`E-MW-999`, `N-AEBS-015`, `N-MW-010`, `AC-MW-010-08`) is rejected
like an unregistered prefix. New identities must use the canonical grammar.

`E-<SUBJECT>-<SEQ>` — retained evidence chain of the closed INC-MW-010
verification record. These IDs are bound inside retained evidence YAML, SysML
evidence/provenance prose, and the INC-AEBS-010 predecessor alignment. Renaming
them would break provenance-bearing records for zero semantic gain. The set is
closed:

`E-MW-008`, `E-MW-010`, `E-MW-011`, `E-MW-012`, `E-MW-013`, `E-MW-014`.

`N-<SUBJECT>-<SEQ>` — need identities already anchored in bench
configuration matrices, evidence records, and the AEBS operational-context
pilot (traceability would silently rot if renumbered). The set is closed:

`N-AEBS-001`…`N-AEBS-014`, `N-AEBS-OP-001`…`N-AEBS-OP-005`,
`N-MW-001`…`N-MW-009`.

`AC-<SUBJECT>-<SEQ>` — acceptance criteria recorded by earlier increments. A
requirement now states its own success criteria (its `successCriteria`
attribute), so no new AC IDs are allocated and none is ever reused. The set
is closed:

`AC-AEBS-FRAME-001`…`AC-AEBS-FRAME-006`, `AC-AEBS-FUNC-001`…`AC-AEBS-FUNC-004`,
`AC-AEBS-INT-001`…`AC-AEBS-INT-005`, `AC-AEBS-LOG-001`…`AC-AEBS-LOG-010`,
`AC-AEBS-OP-001`…`AC-AEBS-OP-005`, `AC-AEBS-PHY-001`…`AC-AEBS-PHY-008`,
`AC-AEBS-S2-001`…`AC-AEBS-S2-008`, `AC-MW-010` (the family reference in the
SysML elements guide), `AC-MW-010-01`…`AC-MW-010-07`,
`AC-MW-FC-001`…`AC-MW-FC-006`, `AC-MW-OC-001`…`AC-MW-OC-006`.

New need IDs use `NEED-<SUBJECT>-<SEQ>`; new evidence IDs use
`EVID-<SUBJECT>-<SEQ>`; new requirements state their success criteria
instead of allocating AC IDs. `NEED` and `N` numbers are separate ID
families: the first middleware need under the readable grammar is
`NEED-MW-001`, independent of `N-MW-001`…`N-MW-009`.

### Free-form prefixes (registered; remainder is a meaningful name)

In the Class column, **CANONICAL** means a project-owned grammar that new
identities may use. **EXTERNAL** means an identity owned outside DE4SDV,
registered only so it is never mistaken for a project ID.

“Pilot index” identifies the historical source of a name. Do not recreate an index to use a name.
Look up current engineering relationships in SysML and past decisions at their recorded revision.

| Code | Meaning | Where used | Example | Class |
|---|---|---|---|---|
| `AO` | Acceptance objective | increment pilot index | `AO-AEBS-010-004` | CANONICAL |
| `ASM` | Assumption | pilot index | `ASM-MW-016` | CANONICAL |
| `ACT` | Actor | pilot index | `ACT-SUBJECT-VEHICLE` | CANONICAL |
| `ALT` | Realization alternative | pilot index | `ALT-MW-KUKSA-001` | CANONICAL |
| `BLK` | Physical element block | pilot index | `BLK-AEBS-PHY-001` | CANONICAL |
| `CAP` | Capability | pilot index | `CAP-AEBS-FCRM` | CANONICAL |
| `CC` | Common capability | pilot index | `CC-MW-001` | CANONICAL |
| `CLS` | Classification record | pilot index | `CLS-AEBS-010-001` | CANONICAL |
| `DEC` | Decision record | pilot index | `DEC-AEBS-LOG-001` | CANONICAL |
| `DEF` | Deferral | pilot index | `DEF-AEBS-PHY-001` | CANONICAL |
| `EC` | Evidence criterion (executed acceptance observation) | pilot index | `EC-AEBS-009B-01` | CANONICAL |
| `FEAT` | Feature | pilot index | `FEAT-AEBS-VEHICLE-TARGET` | CANONICAL |
| `FUNC` | Function | pilot index | `FUNC-AEBS-001` | CANONICAL |
| `ITEM` | Information item | pilot index | `ITEM-INTERNAL-001` | CANONICAL |
| `LCOMP` | Logical component | pilot index | `LCOMP-AEBS-001` | CANONICAL |
| `LPORT` | Logical port | pilot index | `LPORT-AEBS-IN-001` | CANONICAL |
| `MAP` | Signal mapping record | pilot index; the short name of a `LogicalToSoftwareSignalMappingRecord` in SysML | `MAP-MW-008-VEHICLE-SPEED` | CANONICAL |
| `MC` | Method-conformance matrix case | method-conformance specification (`docs/method-evaluation/`) | `MC-01` | CANONICAL |
| `PC` | Pilot contract obligation | declared method-conformance pilot (`docs/method-evaluation/pilot-scope.md`) | `PC-009D-VC-EXISTS` | CANONICAL |
| `PSC` | Pilot scope record | model-resident evaluation scope for a declared pilot (`textual-notation-of-model/`) | `PSC-009D` | CANONICAL |
| `UG` | Unified-plan general acceptance case | unified semantic engineering plan (handoff records archived at the `release-2026-10-11` tag) | `UG-05` | CANONICAL |
| `R0` | Reconciliation work-package handoff item | unified-plan R0 handoff (archived at the `release-2026-10-11` tag) | `R0-4` | CANONICAL |
| `MODEL` | Model artifact index entry | pilot index | `MODEL-AEBS-010-VARIABILITY-CONFIGURATION-SYSML` | CANONICAL |
| `PORT` | Port | pilot index | `PORT-AEBS-IN-001` | CANONICAL |
| `PROBE` | Realization-readiness probe | pilot index | `PROBE-MW-008-AAOS-CUTTLEFISH-BOOT` | CANONICAL |
| `PF` | Bench preflight check | bench tooling | `PF-004` | CANONICAL |
| `QF` | Qualification finding | pilot index | `QF-AEBS-REQ-001` | CANONICAL |
| `REAL` | Realization record | pilot index | `REAL-MW-DIRECT-001` | CANONICAL |
| `SCN` | Bench scenario identity | bench tooling / pilots | `SCN-AEBS-009D-STALE` | CANONICAL |
| `SET` | Needs/requirements set | pilot index | `SET-AEBS-S1-NEEDS` | CANONICAL |
| `C` | Catalogue constraint | feature model | `C001`, `C-ENG-JETSON-REQUIRES-TEGRA-LINUX` | CANONICAL (feature-model namespace — see note) |
| `D` | Derived asset | feature model | `D-ASSET-APPLICATION-MIDDLEWARE-ADAPTER` | CANONICAL (feature-model namespace — see note) |
| `F` | Feature node | feature model | `F-PLATFORM-STACK` | CANONICAL (feature-model namespace — see note) |
| `PL` | Product line | feature-model root | `PL-DE4SDV` | CANONICAL (feature-model namespace — see note) |
| `CLM` | Claim (assurance argumentation) | middleware evidence slice + guide | `CLM-MW-010-01` | CANONICAL |
| `AGT` | Assurance argument (argumentation) | middleware evidence slice + guide | `AGT-MW-010-01` | CANONICAL |
| `CCM` | Counter-claim (argumentation) | middleware evidence slice + guide | `CCM-MW-010-01` | CANONICAL |
| `VM` | Campaign bench virtual-machine host label | bench docs/code | `VM-A`, `VM-B` | CANONICAL (infrastructure label; single-suffix shape sits outside the strict grammar) |
| `H` | Hazard (compliance safety) | hazard analysis artifacts | `H-001` | CANONICAL (domain-standard hazard-ID form) |
| `T` | Threat (compliance security) | threat model artifacts | `T-001` | CANONICAL (domain-standard threat-ID form) |
| `SRC` | External source anchor | model + pilots | `SRC-UNECE-R152` | CANONICAL |
| `STK` | Stakeholder index entry | pilot index | `STK-PRODUCT-LINE-ENGINEER` | CANONICAL |
| `STORY` | Operational story | pilot index | `STORY-AEBS-VEHICLE-TARGET-001` | CANONICAL |
| `SYSML` | External spec anchor (pinned spec/release) | pilots | `SYSML-V2-RELEASE-3f895b7` | EXTERNAL |
| `SAF` | External SAF anchor | pilots | `SAF-CONCEPTUAL-DOMAIN` | EXTERNAL |
| `UNECE` | External regulation anchor | pilots/docs | `UNECE-R152` | EXTERNAL |
| `VAL` | Validation planning scenario | SysML `ValidationPlanningScenario` documentation | `VAL-AEBS-001` | CANONICAL |
| `VP` | Viewpoint selection | pilot index | `VP-AEBS-SENSOR-PACKAGE` | CANONICAL |
| `VSS` | VSS source/simulation mapping record | model + pilots | `VSS-SIM-AEBS-001` | CANONICAL (records *about* the external VSS domain; VSS paths themselves are external identifiers and are never renamed) |
| `DE4SDV` | DE4SDV project artifact reference | pilots/docs | `DE4SDV-VSS-EXT` | CANONICAL |

**Feature-model namespace note (`F`/`C`/`D`/`PL`).** In the PLEML feature
models of ADR 0022, these codes are SysML short names bound into committed
feature configurations, receipts, and generated product models. Each `F-` and
`PL-` ID names the feature or feature tree that restates its node
(`#feature occurrence <'F-PLATFORM-STACK'> platformStack[1]`). The `D-` ID
names the derived-variation dependency.

The `C` code names constraints only. Exclusions and requires constraints keep
the catalogue's constraint IDs as short names: `C001`, `C003`, `C004`, `C005`,
and the execution-environment `C-ENG-` and `C-VEHICLE-` IDs. The requires
constraints that INC-MW-011 phase 9 added take the next free numbers, `C007`
to `C011`; `C002` and `C006` stay with their dropped rules. The `C-`
common-capability node IDs of the YAML catalogue, such as
`C-CAPABILITY-AEBS-VEHICLE-TARGET`, retired with it at step S7. Common content
has no element in a PLEML feature model. The constraint IDs did not retire,
and the registry update of S7 keeps them unchanged.

The codes are short, but they are the established feature-model namespace —
renaming them is a PLE model-and-tooling change, not a naming migration. If
the PLE workstream later revises the feature-model grammar, that revision owns
the rename; this registry is updated the same day.

### Subject-first configuration identities

Configuration identities use the subject-first form
`<SUBJECT>-CONFIG-<SEQ>` (optionally with a sub-sequence). These are stable
configuration identities — do not renumber:

- `MW-CONFIG-001` is the accepted middleware reference-member configuration
  (bound as `configurationIdentity` in the INC-MW-010 evidence record).
- `MW-CONFIG-002` is the S-CORE-integrated middleware reference-member
  configuration (`INC-MW-011`).
- `AEBS-CONFIG-010-001` is the INC-AEBS-010 test-article configuration
  decision.
- `DRIVING-CONFIG-001` is the AutoE2E closed-loop driving candidate
  configuration (`INC-DRIVING-001`).
- `DRIVING-CONFIG-002` is the VisionPilot driver-assistance candidate
  configuration (`INC-DRIVING-002`).
- `HMI-CONFIG-001` is the configured product of the HMI display
  (INC-HMI-001 phase 9).
- `EE-CONFIG-001` is the configured product of the vehicle network
  (INC-EE-001 phase 9).
- `EE-CONFIG-002` is the configured product of the timed zonal vehicle network
  (INC-EE-002 phase 9).
- `ODD-CONFIG-001` is the configured product of the runtime ODD monitor
  (INC-ODD-001 phase 9).

### External names that merely look like IDs (not registry entries)

`S-CORE`, `SAF-SysMLV2`, `SYSML-V2-SPEC-7`, `MBSE4U-SYSMOD-PROBLEM-STATEMENT`,
`COVESA-VSS-VEHICLE-SPEED` are external project/spec/library names. They are
exempt from registry validation; new external names are added to the checker's
exempt list deliberately, never silently.

Unregistered prefixes or subjects fail `scripts/check_naming.py`.

## 6. Subject-namespace registry

| Code | Meaning | Scope notes |
|---|---|---|
| `AEBS` | Autonomous Emergency Braking System | System 1 AEBS product-line subject; includes the AEBS visualization System 2 test system |
| `DRIVING` | Automated-driving planning and control | Candidate driving capabilities; distinct from AEBS and middleware integration. Registration allocates identities, not product-line admission or production readiness. |
| `HMI` | HMI display | What the HMI display shows the driver and how it is drawn; distinct from AEBS, driving and middleware integration. Registration allocates identities, not product-line admission or production readiness. |
| `MW` | Middleware | Registered compact trace namespace: `MW = Middleware` inside identifiers (`INC-MW-010`, `REQ-MW-*`, `AC-MW-010-02`, `MW-CONFIG-001`). Canonical semantic names never use it: filenames use `middleware_*`, SysML packages use `Middleware` (batch 1 migrated these). New trace-ID families SHOULD pick a readable subject code; `MW` is retained because existing AC/VC/EVID/E/GAP/BL/CLM/AGT/CCM/REQ/N families for the middleware subject are stable, provenance-bearing identities. |
| `EE` | E/E architecture | The computers, ECUs, sensors and actuators of a vehicle, the networks that join them and the power distribution that supplies them. It is distinct from AEBS, driving and middleware integration. Registration allocates identities, not product-line admission or production readiness. |
| `ODD` | Operational Design Domain | Operating conditions, spatial zones, formal ODD specifications, runtime compliance monitoring and exit handling for automated-driving and driver-assistance capabilities. It is distinct from AEBS, driving, HMI, middleware and E/E architecture. Registration allocates identities, not product-line admission, safety approval or compliance. |
| `VEHICLE` | Whole-vehicle system root | Level 1 whole-vehicle system context, cross-domain requirements, and vehicle integration roots. Registration allocates identities, not product-line admission or certification. |
| `ADAS` | ADAS and automated driving | Level 2 ADAS/AD subsystem grouping sensing, driving/AEBS, and ODD monitoring. Registration allocates identities, not product-line admission or safety approval. |
| `PLATFORM` | Shared platform software | Shared vehicle software platform realizations (SAF Physical Domain `#PhysicalSoftwareRealization`: operating systems, hypervisors, middleware, execution runtimes, and adapters) and cross-cutting logical base services. Registration allocates identities, not product-line admission or production readiness. |
| `UNECE` | UNECE regulation anchor | Subject of the `SRC-UNECE-R152` form (`TYPE=SRC`, `SUBJECT=UNECE`, remainder `R152` is the free-form rest segment, not a subject) |
| `EXAMPLE` | Method tests (reserved) | Reserved for method tests and throwaway increments (for example `INC-EXAMPLE-001`), so they never edit this registry; real engineering content never uses it. |

New subjects (e.g. a future `PER` perception subject) must be added here in
the same commit that first uses them.

## 7. File and directory naming

| Artifact | Convention | Example |
|---|---|---|
| Project-owned SysML filenames | `lower_snake_case.sysml` | `aebs_logical_architecture.sysml` |
| Python modules | `lower_snake_case.py` | `check_model_sync.py` |
| Directories | `lower-kebab-case` | `feature-configurations/` |
| YAML artifact/config filenames | `lower-kebab-case.yaml` | `middleware-v-and-v-evidence.yaml` (legacy) → `middleware-v-and-v-evidence.yaml` |
| Conventional docs | fixed names | `README.md`, `VIEWS.md`, `AGENTS.md` |
| Topic docs | `lower-kebab-case.md` | `bounded-phase12-closure.md` |
| Generated diagrams | produced by the generator from the view identity | `diagram-aebsLogicalStructureView.svg` |

Lifecycle status words (`candidate`, `draft`, `invalid`) must live in
metadata, not in stable filenames. The only exception is when the name states
the artifact class. For example, a deliberate example fixture uses
`example-…`, and a deliberately invalid fixture lives under `fixtures/`.

Increment numbers must not define the filesystem structure of canonical
engineering concerns. `aebs_010_visualization_framing.sysml` is the canonical
counter-example that scheduled migration (see the migration manifest) removes;
new work must never follow it.

## 8. SysML naming

- **Filenames:** Use `lower_snake_case.sysml`, named for the enduring
  engineering concern (or, for immutable increment records, explicitly by that
  record). Enduring concerns include system boundaries, operational context, stakeholder
  needs, requirements, functional architecture, logical architecture,
  physical/software realization, variability/configuration, and
  verification/evidence.
- **Global packages:** one unique semantic package per file, PascalCase with
  the `DE4SDV_` project prefix: `DE4SDV_AEBSLogicalArchitecture`. The legacy
  inner nesting `package Features { package AEBS { … } }` inside older slices
  is tolerated but not canonical. New files use the flat unique global package
  only, and nested shapes must not be propagated.
- **Definitions (`part def`, `requirement def`, enums, …):** semantic
  PascalCase, no lifecycle numbers unless the definition intentionally is
  that lifecycle record.
- **`Vehicle` vs `SDV` naming:** Never combine `SDV` and `Vehicle` in
  filenames, packages, or declarations (`sdv_vehicle_*`, `SDVVehicle*`,
  `VehicleSDV*`). Use `Vehicle*` for whole-vehicle and domain-level assets
  (`DE4SDV_VehicleSystem`, `VehicleSystem`, `DE4SDV_VehicleLogicalArchitecture`,
  `VehicleLogicalSystem`, `DE4SDV_VehiclePhysicalArchitecture`,
  `VehiclePhysicalSystem`, `VehicleRequirements`, `VehicleIntegrationRequirements`). This keeps logical roots realization-neutral and
  avoids `DE4SDV_SDV*` repetition. Reserve `SDV*` for the product-line
  identity (`SDVProductLine`) and concrete SDV platform or middleware
  realization components (`SDVPlatformStack`, `SDVCoreBoundary`,
  `DE4SDV_AAOSSDVMiddlewareBoundary`).
- **Usages/instances:** lowerCamelCase (`memberProduct`). A new increment
  usage is named for what the increment is about and carries its `INC-…`
  identity as its declared short name. Write
  `occurrence <'INC-EXAMPLE-001'> sensorDiagnosticsIncrement : SensorDiagnosticsIncrement`,
  not `incEXAMPLE001`. Existing increment usages (`incMW002`, `incAEBS010`)
  keep their names (owner decision D15, 2026-10-15).
- **IDs:** A new model element's registered ID is its SysML short name, as in
  `requirement <'REQ-MW-010'> reqDeliverReferenceVehicleSpeed`. IDs that
  earlier elements carry in their doc text stay valid.
- **Views:** lowerCamelCase semantic identity
  (`aebsLogicalStructureView`). An enduring canonical view introduced by an
  increment takes the semantic name and keeps the increment as provenance in
  its doc. Only a view that is intentionally an immutable snapshot of one
  increment keeps the increment in its identity.
- **Upstream/vendor-owned naming is never normalized.** ROS 2 topic/service
  names, Autoware package names, AAOS APIs, and VSS paths keep their exact
  external spelling. AUTOSAR identifiers, external standards identifiers, and
  Sysand library files (`.sysand/lib/…`) also keep their exact external
  spelling.

### Living shared-assets architecture naming

Name each file and package under `textual-notation-of-model/packages/shared-assets/`
for the system or engineering concern it owns. Do not use `*_framing.sysml`
or a package name ending in `Framing`. Use `*_system.sysml` for a separate
system boundary. Do not create a file just to fit the pattern.

Keep the work charter, scope lists and baseline decision outside shared
assets. A viewpoint can still frame a stakeholder concern. Keep technical
assumptions, gaps and evidence limits where they apply. See the
[workflow](../../methodologies/sysmod-sysmlv2/increment-workflow.md#workflow-phases).
The check permits only the existing verification scenarios, stop condition
and predecessor decision that use `InScopeItem` or `IncrementLifecycleDecision`.
They do not authorize new scope lists. Legacy slices under `packages/features/`
keep their names until migration.

Architecture layers follow these rules:

- **E/E realization roots (`#PhysicalEERealization`):** Every anchored
  `part def` name must end with `EERealization`. Bare `*Physical` or
  `*PhysicalSystem` suffixes are forbidden.
- **Software realization roots (`#PhysicalSoftwareRealization`):** Every
  anchored `part def` name must end with `SoftwareRealization`.
- **Logical architecture roots (`#LogicalArchitecture`):** Every anchored
  `part def` name must end with `LogicalSystem` or `LogicalArchitecture`.
  Neither its name nor its direct specialization base may carry `EE`,
  `Physical`, `Software`, `Hardware`, `OS`, `Middleware`, `SCORE`, or `AAOS`
  tokens.
- **Logical root composition:** Composed part names and types inside
  `#LogicalArchitecture` roots and logical integration roots (such as
  `VehicleLogicalSystem`) must stay technology-neutral. They must not contain
  `EE`, `Physical`, `Software`, `Hardware`, `OS`, `Middleware`, `SCORE`,
  `AAOS`, `PlatformStack`, or `ExecutionEnvironment` tokens.
- **Physical integration root composition:** Composed part names and types
  inside physical integration roots (such as `VehiclePhysicalSystem`) must not
  end with bare `Physical` or `PhysicalSystem`. Anchored discipline parts use
  explicit `*EERealization` and `*SoftwareRealization` names. For example,
  `PerceptionSensorsEERealization` describes hardware and
  `PerceptionSoftwareRealization` describes software. Neither the platform
  stack nor the target environment catalogue is a vehicle discipline.

## 9. Canonical engineering-concern vocabulary

Examples of enduring engineering concerns and their owners:

| Concern | File | Global package |
|---|---|---|
| System boundary | `driver_assistance_system.sysml` | `DE4SDV_DriverAssistanceSystem` |
| Operational context | `aebs_operational_context.sysml` | `DE4SDV_AEBSOperationalContext` |
| Stakeholder needs / requirements | `aebs_needs_requirements.sysml` | `DE4SDV_AEBSNeedsRequirements` |
| Functional architecture | `aebs_functional_architecture.sysml` | `DE4SDV_AEBSFunctionalArchitecture` |
| Logical architecture | `aebs_logical_architecture.sysml` | `DE4SDV_AEBSLogicalArchitecture` |
| Physical/software realization | `aebs_physical_software_realization.sysml` | `DE4SDV_AEBSPhysicalSoftwareRealization` |
| E/E realization | `*_physical_ee_realization.sysml` | `DE4SDV_*PhysicalEERealization` |
| Variability/configuration | `aebs_variability_configuration.sysml` | `DE4SDV_AEBSVariabilityConfiguration` |
| Verification evidence | `*_verification*.sysml` / `*_evidence.sysml` — one convention, stable semantic modules allowed | — |

Notes:

- Scenario-specific verification files (bicycle, pedestrian, degraded input,
  override, non-activation, partial intervention, regulatory criterion) are
  stable semantic modules and keep their own files.
- `aebs_needs_requirements.sysml` combines stakeholder needs and requirements
  in one slice by deliberate history (the increment delivered both). Splitting
  needs from requirements is a model-architecture change, not a rename; it is
  recorded as a recommendation in the migration manifest, not silently done
  here.
- Phase 8 has two kinds of realization package: the software realization (the
  physical/software realization row) and the E/E realization. The increment
  workflow (`methodologies/sysmod-sysmlv2/increment-workflow.md`, "Workflow
  phases") states what each holds.
- Do not force every verification concern into one huge file, and do not
  create parallel "increment-numbered" architecture models next to canonical
  concern models.

## 10. Authority of artifact classes

- **SysML** owns engineering semantics: definitions, usages, requirements,
  needs, concerns, views, allocations, gaps, evidence contracts.
- **GitHub Issues and Milestones** track active work. Configuration management
  records closed baselines. Keep historical references at their original revision.
- **YAML** can carry source references and planning or evidence metadata.
  It must not duplicate SysML semantics.
- **Generated artifacts** (`VIEWS.md`, `diagrams/*.svg`, scenario manifests,
  product-model projections, `.meta.json`) follow their generator and their
  canonical source identities. Never hand-rename generated output while the
  generator still emits the old name.
- **Code, scripts, tests, CI** reference canonical paths and identities
  literally; they are migrated with the same commit as the rename they
  reference.

Historical ADRs, retained evidence, baseline registers, and merged-PR
descriptions preserve the terminology of their revision; history is not
rewritten.

## 11. Enforcement — governed textual surface

`scripts/check_naming.py` (wired into `scripts/check_repo.py`) validates these
objective rules:

- project-owned SysML filename shape;
- unexplained increment-number patterns in canonical concern filenames;
- adjacent redundant `SDV` + `Vehicle` tokens in project-owned SysML
  filenames and declarations;
- shared file and package names, reserved charter terms in code,
  architecture-layer suffixes and logical/physical root
  composition names (§8);
- the abbreviation policy for new names;
- registered identifier prefixes and subject namespaces;
- stale generated-diagram filenames.

### Governed textual surface (identifier scanning)

Identifier scanning covers the project-owned text artifacts where governed
IDs actually live — `.sysml`, `.yaml`/`.yml`, and `.md` under:

`textual-notation-of-model/packages`, `methodologies/sysmod-sysmlv2`,
`approach/`, `model-based-product-line-engineering/`, `implementation/`,
`configuration-management/`, `continuous-homologation/`, `compliance/`,
`devsecops/`, `simulation/`, `sysmlv2-api/`, `docs/`,
`de4sdv/semantic/contract-data/`.

Artifact-aware rules (small and explicit, no heuristic parser):

- **SysML**: comments, doc blocks, and quoted strings are scrubbed before
  scanning — SysML prose is not a governed identifier surface; code tokens
  are. A short name (`occurrence <'INC-AEBS-010'> incAEBS010`) is a code token that
  carries the element's identity, so it is scanned like a YAML value. Other
  governed IDs appear in YAML/MD companions, not SysML prose.
- **YAML**: scanned raw — identifiers inside normal scalar values, including
  quoted values, are governed data (`requirement_id: "REQ-AEBS-001"` is
  checked).
- **Markdown**: fenced code blocks are illustrative examples and are
  stripped; inline and prose text stays governed.

**Deliberately not token-scanned (normative narrowing):**

- **Python sources** (`*.py`) — executable realizations whose string
  literals include regex fragments and test fixtures; tests deliberately
  contain invalid examples. Governed identities appearing in Python are
  covered by the migration guard tests instead. This is documented policy,
  not an omission.
- **Named path exemptions** (the conventions doc itself stays fully governed):
  - upstream/vendored libraries (`**/libraries/`), historical snapshots
    (`**/snapshots/`), synthetic fixtures (`**/fixture/`, `**/fixtures/`), and
    generated diagrams (`**/diagrams/`);
  - retained-evidence directories (`implementation/*/evidence/`), immutable ADR
    history (`docs/architecture-decisions/`), and retained raw bench-evidence
    JSON (`scenario-evidence.json`, `run-metadata.json`);
  - placeholder example templates (the `draft/example`
    hazard/threat/evidence-register templates);
  - the historical 009C–009I implementation-plan record;
  - the naming QA/manifest docs, which quote unregistered forms as
    counterexamples.
- **Git-ignored bench runtime workspaces**
  (`implementation/*/workspace/...` that `git check-ignore` confirms is
  ignored): vendored upstream source checkouts and build outputs produced
  by bench prepare/build scripts. Their identifiers follow upstream naming
  and are runtime material, not committed governed data. The exemption is
  behavioral, not a blanket path rule: any tracked file under such a directory
  stays governed. A clean CI checkout and a developer checkout with a built
  workspace therefore behave identically.
- **Non-governed look-alikes** sit outside the grammar by construction or by
  the named external list:
  - hash-algorithm names (`SHA-256`, `SHA-1`), GitHub line anchors
    (`#L743-L754`), charset fragments, and mixed-case prose (`SERVER-IPv4`,
    `AI-Ready`);
  - the release designation of a specification cited by an upstream record (`R`
    with a two-digit year and month, in Markdown);
  - external project names (`S-CORE`, `SAF-SysMLV2`, …);
  - retained evidence-index filenames (`VIDEO-EVIDENCE-DISPOSITION.md`, an
    artifact label of the INC-AEBS-010 campaign, not a project identity).

**What the checker cannot do (honest boundary):** It validates syntax
against the registries plus the enumerated grandfathered identity sets
(§5.1). Retired grammars (`E-`, `N-`) are therefore enforced
deterministically: enumerated identities pass, and sibling spellings fail.
Provenance rules that cannot be enumerated, such as subject selection for a
brand-new increment family, remain **review policy**. Human reviewers check
them against this document.

Violations are fixed by migration with an explicit old → new mapping in the
migration manifest — never by weakening the checker.
