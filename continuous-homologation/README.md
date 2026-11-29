# Continuous Homologation

Status: **incubating**. This directory defines the DE4SDV System 2
continuous-homologation contract, evidence-preparation expectations, and
update-impact disposition template. It does **not** provide an automated
approval pipeline, a Software Update Management System (SUMS) certificate,
virtual-testing legal equivalency, compliance evidence, certification, or
vehicle type approval.

## ASELCM scope

Continuous homologation is a **System 2 capability** that prepares, links,
versions, qualifies, and reviews assurance evidence for **System 1** SDV
product-line variants:

- **System 1 (SDV product line and configured variants):** owns vehicle-level
  features, requirements, architectures, software-update safety and RXSWIN
  readout behaviors, and configured member products.
- **System 2 (DE4SDV life-cycle engineering and assurance system):** owns
  regulatory traceability, per-regulation RXSWIN inventories, reverse
  change-impact analysis, update disposition records, target-configuration
  compatibility checks, virtual-test qualification and invalidation tracking,
  and long-term evidence retention.
- **System 3 (DE4SDV governance and methodology ecosystem):** owns ADRs,
  method contracts, regulatory source baselines, and controlled changes to the
  System 2 continuous-homologation process itself.

## Zero-drift source-of-truth split

Continuous homologation follows DE4SDV's single-source-of-truth discipline
(ADR 0020 and ADR 0022). It does **not** introduce hand-authored standalone
YAML registers that duplicate elements already governed in SysML v2. Each kind
of assurance information lives in the single medium that owns it:

| Information domain | Authoritative medium | Rationale |
|---|---|---|
| Regulatory source anchors (`ControlledRegulatorySource`), requirement provenance (`RegulatorySourceAssociation`), allocations (`allocatedTo`, `SoftwareToNodeAssignment`), PLEML member configurations, and `VerificationCase` links | **SysML v2 model** (`textual-notation-of-model/`, `model-based-product-line-engineering/`) | Single engineering authority; prevents register-to-model drift. |
| System 2 contract, claim boundaries, evidence index, and human update-impact dispositions (including *"no authority notification required"* rationales) | **Markdown** (`continuous-homologation/`, `configuration-management/`) | Human-reviewed governance and engineering judgment calls, consistent with ADRs and [`baseline-register.md`](../configuration-management/baseline-register.md). |
| Per-regulation RXSWIN software/hardware inventories and reverse-impact snapshots | **Computed from the frozen SysML v2 model** (via revision-bound semantic queries) | Mechanically derived from an exact commit SHA and semantic binding rather than hand-copied. |
| Build digests, container/model pins, and bench virtual-test metadata | **Existing machine-consumed bench lockfiles and evidence records** (`runtime-lock.yaml`, executable-integration evidence records) | Structured files exist only where an executable runner writes or validates them. |

## Core System 2 capabilities

Grounded in `SRC-UNECE-R156` (software-update management, structured for
per-regulation RXSWIN assignment) and `SRC-EU-2018-858-ANNEX8` (virtual-test
qualification and model-change invalidation), continuous homologation requires
five governed capabilities:

### 1. Per-regulation RXSWIN inventory and integrity identification

Every applicable regulatory anchor of a configured member product maps to its
own dedicated Regulation X Software Identification Number (RXSWIN) record
rather than a single coarse vehicle version. A complete baseline entry links:

- the regulatory anchor (`SRC-...`), mandated series of amendments, and
  configured member product;
- the exact model baseline (Git commit SHA, semantic binding ID, and
  `sysand-lock.toml` SHA-256 digest);
- the allocated software elements (derived from `PhysicalAllocationElement`
  traces) with artifact versions, canonical byte-form specifications, and
  SHA-256 integrity validation digests;
- the allocated hardware compute nodes (derived from
  `ComputeNodeAllocationElement` and `SoftwareToNodeAssignment`);
- any pinned type-approval-relevant configuration parameters; and
- the prior RXSWIN identifier superseded by an update, plus read-back
  consistency verification against an instance's reported software manifest.

### 2. Change-impact assessment and recorded dispositions

A software update includes changes to **configuration parameters** as well as
executable software. For every assessed software or parameter change candidate,
System 2 requires:

- **Graph-backed reverse impact:** tracing from changed physical software
  elements, compute nodes, or parameters back through allocations, shared
  interfaces/flows (system interdependencies), requirements, regulatory
  anchors, and existing verification cases; and
- **A permanent Markdown disposition record** using
  [`update-impact-disposition-template.md`](update-impact-disposition-template.md)
  that explicitly answers:
  1. the purpose and criticality of the update;
  2. affected systems, functions, and interdependent systems;
  3. which affected systems are regulatory-scoped / type-approved;
  4. whether fulfillment of any regulatory requirement is affected;
  5. whether any type-approval parameter or information-package entry changes;
  6. whether prior verification or test results still cover the modified
     configuration, or which verification cases require re-execution;
  7. whether any other system required for safe and continued operation or
     post-registration functionality is affected;
  8. whether approval-authority notification or approval extension is required
     and whether each affected RXSWIN must increment; and
  9. the delivery channel, execution mode, skilled post-update action flag,
     safety/security confirmations, V&V evidence links, and user-notice
     reference.

**Non-notified decision auditability:** Dispositions concluding that an update
does *not* affect type approval or require authority notification must still be
recorded and retained with their full rationale and evidence links so periodic
sampling audits can inspect both notified and non-notified engineering
decisions.

### 3. Target-configuration compatibility gate

Before an update package is marked ready for release to a target configuration,
System 2 checks compatibility against:

- the valid PLEML member-product configuration in the product line; and
- the target configuration's last known hardware and software baseline.

Release readiness is blocked (`incompatible` or `blocked_unknown_baseline`)
whenever a hardware constraint, software dependency, or target baseline is
incompatible or unknown.

### 4. Virtual-test model qualification and invalidation

Simulation and digital-twin evidence must carry explicit qualification status
and honest legal boundaries grounded in `SRC-EU-2018-858-ANNEX8`:

- **Legal scope boundary:** Virtual testing can replace a prescribed physical
  type-approval test only where an applicable regulatory act explicitly
  authorizes virtual testing and the approval authority agrees. The standard
  list of acts authorized for virtual testing covers specific structural,
  geometric, and lighting subjects and does **not** authorize replacing
  physical vehicle tests for ADAS, AEBS, or software-update approval. Where a
  regulation lacks virtual-test replacement authority, simulation remains
  bounded engineering evidence only.
- **Seven-part virtual test pattern:** Every simulation bench contributing
  assurance evidence documents its *purpose*, *structure model*, *boundary
  conditions*, *load assumptions*, *calculation* (solver, step size, time
  domain), *assessment* (criteria and pass/fail logic), and *documentation*
  (reproducible scripts and tool pins).
- **Fail-closed physical-correlation status:** Every virtual test record
  declares one explicit correlation state:
  - `not_validated_physically` (default for simulation-only benches);
  - `partially_correlated`;
  - `validated_with_authority_report`; or
  - `invalidated_pending_revalidation`.
- **Automatic invalidation on drift:** Any change to a pinned simulator build,
  mathematical model artifact, vehicle/sensor model, or target software
  interface outside the validated envelope transitions the qualification state
  to `invalidated_pending_revalidation`.
- **Explicit blind spots and reproducibility:** Every record states what the
  simulation cannot show (real targets, surfaces, illumination, test masses,
  real actuation hardware, physical tamper resistance, or authority
  assessment) and pins the exact tool versions and rerun instructions needed
  for independent Technical Service reproduction.

### 5. Two-part audit index and long-term retention

As noted in [`baseline-register.md`](../configuration-management/baseline-register.md),
hosted CI run artifacts and logs expire after platform retention windows.
Continuous-homologation records must therefore be preserved independently of
transient CI storage:

- separate **formal submission index** items from **retained inspection**
  artifacts;
- bind retained evidence files to immutable content digests (SHA-256 with a
  named canonical byte form); and
- tag disposition, RXSWIN, compatibility, and evidence indexes for long-term
  retention (minimum 10 years after production discontinuation in a real
  homologation program).

## Current baseline alignment (honest state)

Using the existing AEBS / `SRC-UNECE-R152` slices as a concrete reference for
what exists in DE4SDV today versus what remains open:

- **Present today:** `ControlledRegulatorySource` and
  `RegulatorySourceAssociation` traces in SysML v2, `allocatedTo` and
  `SoftwareToNodeAssignment` architecture allocations, revision-bound semantic
  API bindings (`baseline-register.md`), forward requirement impact queries,
  and bounded executable-integration evidence records (`implementation/`).
- **Open System 2 gaps (explicitly not claimed yet):** automated reverse-impact
  and per-regulation RXSWIN bill-of-materials queries in `de4sdv-semantic`,
  signed build-provenance manifests, physical-to-virtual correlation reports
  (all current simulation benches are `not_validated_physically`), and a
  System 1 software-update / RXSWIN modeling increment.

## Evidence expectations

Every evidence artifact linked from this directory must identify:

- the System 1 feature, variant, behavior, hazard, threat, or regulatory
  anchor (`SRC-...`);
- the System 2 model baseline, simulation/bench asset, or process that
  generated or manages the evidence;
- the System 3 decision, standard, or governance rule that shaped the
  expectation;
- the evidence maturity (`draft`, `example`, `reviewed`, or `bounded_observed`)
  and virtual-test correlation status (`not_validated_physically` unless a
  physical validation report exists); and
- any assumptions, simulation blind spots, or unresolved expert-review needs.

No repository artifact may present draft or simulation evidence as certified,
homologated, or legally approved.

## Directory artifacts

- [`evidence-register.md`](evidence-register.md) — draft/example index linking
  evidence items to ASELCM layers, regulatory anchors, baselines, and
  virtual-test correlation status.
- [`update-impact-disposition-template.md`](update-impact-disposition-template.md) —
  reusable Markdown template for recording software and configuration-parameter
  update impact assessments and non-notified decision rationales.
- Related control surfaces:
  [`configuration-management/README.md`](../configuration-management/README.md),
  [`configuration-management/baseline-register.md`](../configuration-management/baseline-register.md),
  and [`compliance/regulations/README.md`](../compliance/regulations/README.md).
