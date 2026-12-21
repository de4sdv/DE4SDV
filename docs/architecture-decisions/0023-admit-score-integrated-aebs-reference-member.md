# ADR 0023: Admit the S-CORE-integrated AEBS reference member

## Status

Accepted

The owner accepted this record on 2026-11-13.
It was drafted as `Proposed` in phase 9 of INC-MW-011 (2026-10-22). The
draft named the runnable proof of phase 10 as an input of the owner's
decision in phase 12. The owner accepted it before that proof. The draft
itself called the staging the owner's choice for this member, not a rule,
and [ADR 0014](0014-ratify-initial-aebs-product-line-scope.md) keeps
membership independent of evidence status. The runnable proof stays an
obligation of INC-MW-011 phase 10: it is evidence about the member, not a
condition of its membership (decision 8).

The governed scope, its validator and the admission rule change in the pull
requests that the Consequences name. Until the scope pull request lands, the
model still admits only the two members that ADR 0014 and [ADR
0022](0022-adopt-pleml-as-product-line-authority.md) govern. On the same day
the owner made the HMI display common to every member (ADR 0026). Decisions 1,
2, 3 and 5 follow that decision; decision 6 leaves open what the display shows.

> Note (2026-11-14): this record was merged on 2026-11-14 without the contact
> with the S-CORE maintainers that its Consequences plan before acceptance. On
> 2026-11-14 the owner decided that there is no such contact.

## Context

### The governed scope

ADR 0014 governs two planned members: the standalone and the AAOS-integrated
Autoware AEBS reference members. Its only admitted product variability is
Vehicle Platform Integration Mode, with the alternatives Standalone and AAOS
Integrated, bound during Development. Eclipse S-CORE is a reference-only
alternative. Portfolio membership is independent of local increment,
configuration, implementation and evidence status. A new planned member
needs the six items of the ADR 0014 change control.

ADR 0022 made PLEML the configuration-validity authority. The governed scope
stays the admission authority, so a configuration can be valid without being
admitted. ADR 0022 keeps the derived-realization clause of ADR 0014 as an
admission rule. At its acceptance, the catalogue configured operating
system, hypervisor and middleware, and admission classified them as derived
realizations.

### The question of INC-MW-011

The middleware integration layer of DE4SDV is realized only on AAOS SDV. The
product line names Eclipse S-CORE as a middleware alternative, but no planned
member uses it. So product-line engineers, architects and reviewers cannot
judge S-CORE as an open-source automotive middleware option. This is the
problem statement of INC-MW-011.

The increment asks whether S-CORE can realize the layer on the Linux host of
a two-domain member product. Its lifecycle decision decides membership from
the realization coverage and the runnable proof. Declaring the member needs
a scope revision that the owner accepts in an ADR. The increment charter
puts that record in phase 12, and the
[migration plan](../plans/2026-10-19-pleml-product-line-authority.md) asks
phase 9 to deliver it.

### The two sides of one SoC

Phase 9 gave the SDV feature model a main side and a guest side on one SoC
(owner decisions of 2026-10-21 and 2026-10-22):

- The main side is the execution domain that runs the vehicle application.
  With KVM it is the KVM host. `operatingSystem` selects its operating
  system.
- The guest side is a second execution domain under the hypervisor, or none.
  The groups `guestOperatingSystem` and `guestMiddleware` select its
  operating system and middleware.
- `middleware` is the middleware that the vehicle application integrates
  with, through the derived adapter. Eclipse S-CORE and AUTOSAR Adaptive run
  on the main side. The AAOS SDV partner runs in the guest (C009).
- `hmiDisplay` is an optional capability with no shared asset yet. It
  requires AAOS SDV in the guest (C010).

The correspondences of the feature model classify the guest choices by the
alternative they realize. `guestAndroid` and `guestAndroidSDV` correspond to
AAOS Integrated, and `noGuestOS` and `noGuestMiddleware` to Standalone. The
ADR 0022 note on the guest side (2026-10-22) records the owner decision
behind this reading. The ADR 0022 amendment of the derived-realization
clause also covers `guestOperatingSystem`, `guestMiddleware` and
`middleware` in its partner role, for every member. This record builds on
that note. Since phase 9, no main-side operating-system choice is a derived
realization: Linux corresponds only to the common Linux/ROS 2 Autoware
runtime.

Two configurations matter here:

- MW-CONFIG-001, the configuration of the AAOS-integrated member, runs
  Autoware on Linux on the main side. AAOS SDV runs in an Android guest
  under KVM, with no display. The configuration is admitted and needs no
  exemption.
- The S-CORE reference configuration runs Autoware on Eclipse S-CORE on Linux
  on the main side, which is also the KVM host. Its AAOS SDV guest under KVM
  shows the HMI on a display. It is valid and derives the Autoware-to-S-CORE
  adapter. It is not admitted: Eclipse S-CORE is reference-only, and the
  display has no governed-scope element. Its `kvm` and guest choices realize
  AAOS Integrated, so admission also reports the missing AAOS SDV partner.

These texts describe the model as phase 9 left it. ADR 0026 changes two of
its facts: every member selects the HMI display, and C010 goes.

The product models state where each layer runs. The platform-stack superset
connects Eclipse S-CORE and AUTOSAR Adaptive to the main-side operating
system, and the guest middleware to the guest operating system. Only the
guest operating system connects to the guest port of the hypervisor. The
AAOS SDV variant of `middleware` references the AAOS SDV of the guest, so a
product model holds one AAOS SDV instance. In a product, a variant that the
product does not select is meant to have no value. Its boundaries are then
meant to be empty. This is the intended semantics of a SysML v2 variation,
which the specification states but does not yet formalize. Interface usages
default to the multiplicity `[0..*]`, so the licensed validation checks the
form, not the number of instances.

### Owner decisions

On 2026-10-21 the owner chose a staged path for the S-CORE member, through
a third alternative of Integration Mode. Phase 9 drafts this record, and the
owner decides on it in phase 12, after the phase-10 proof. Staging meets the
charter, the lifecycle decision and the migration plan together. On the
same day the owner placed the AAOS-integrated member on one chip: Autoware
on the Linux host, with the AAOS SDV guest under KVM. On 2026-10-22 the
owner chose the two-sided tree, with the display as an optional capability.

On 2026-11-13 the owner made the HMI display common to every member, with a
realization that follows the integration mode (ADR 0026), and accepted this
record. So:

- The decision on this record in phase 12, after the phase-10 proof
  (2026-10-21), is replaced by the acceptance of 2026-11-13 (decision 8).
  The third alternative of Integration Mode stays.
- The display as an optional capability (2026-10-22) is replaced by the
  common display of ADR 0026 (2026-11-13). The two-sided tree stays.
- The one-chip AAOS-integrated member (2026-10-21) stays. Its guest without
  a display is replaced by ADR 0026 (2026-11-13): that member gets a display
  in its AAOS SDV guest.

## Decision

The DE4SDV AEBS product line gets a third planned member, through a third
alternative of Vehicle Platform Integration Mode. The owner accepted this
record on 2026-11-13 (decision 8). The governed scope records the member,
and admission follows, when the scope pull request of the Consequences
lands.

1. **A third planned member.** The **S-CORE-Integrated Autoware AEBS
   Reference Member** runs on one SoC:
   - Autoware, its Linux/ROS 2 runtime and the AEBS emergency intervention
     command path stay on the Linux main side;
   - Eclipse S-CORE on the main side is the middleware that Autoware
     integrates with, through the derived adapter;
   - an AAOS SDV guest under KVM shows the AEBS HMI on a display, the HMI
     display that ADR 0026 makes common to every member;
   - the one-way cross-domain HMI path carries the AEBS signals from the main
     side into the guest.

   Its owner is the DE4SDV maintainers. The decision authority is Orkun
   Yilmaz, DE4SDV technical lead and maintainer, as in the initial scope
   decision record.
2. **A third alternative.** Vehicle Platform Integration Mode gets a third
   alternative, **S-CORE Integrated**. Integration Mode stays the only
   admitted product variability. Each of its alternatives characterizes
   exactly one planned member. The integration-mode decision still binds
   during Development, for S-CORE Integrated too: its middleware and guest
   side are fixed when the member is engineered. The HMI display also binds
   during Development, as common content of every member (ADR 0026), not
   with the alternative. No later binding is admitted. The draft bound the
   display with the alternative; ADR 0026 replaced that on 2026-11-13.
3. **What S-CORE Integrated derives.**
   - **A new topology.** The S-CORE two-domain topology is a new derived
     realization. The Linux main side with Eclipse S-CORE is also the KVM
     host, and an AAOS SDV guest under KVM holds the HMI display. The
     cross-domain HMI path joins them. This record names the path, not its
     transport: the transport is realization content of the integration
     layer.
   - **Shared realizations.** S-CORE Integrated shares the Android/KVM
     topology and the adapter realization with AAOS Integrated. So `kvm`,
     `guestAndroid` and `guestAndroidSDV` correspond to both integrated
     alternatives. The adapter stays a derived realization, never a feature
     or a manual product choice.
   - **Eclipse S-CORE is admitted.** It leaves the reference-only set, and
     `eclipseSCORE` corresponds to S-CORE Integrated. It is the choice that
     tells the S-CORE member apart from the AAOS-integrated member. A
     configuration that pairs it with a reference-only application, such as
     Apollo or Openpilot, stays not admitted.
   - **The display.** The HMI display is common content of every member
     (ADR 0026). So it tells no member apart and corresponds to no
     alternative. An admitted S-CORE member selects it, as every member
     does. Its place derives from the alternative: in this member, the AAOS
     SDV guest. The draft had `hmiDisplay` correspond to S-CORE Integrated;
     ADR 0026 replaced that on 2026-11-13.
   - **CLS-MW-004.** The feature candidate CLS-MW-004, an AAOS SDV HMI guest
     next to the Linux host, was to get S-CORE Integrated as its counterpart,
     not AAOS Integrated (owner decision of 2026-10-21). That decision predates
     ADR 0026: since 2026-11-13 the AAOS-integrated member also has a display
     in its AAOS SDV guest, so the characteristic holds for both integrated
     alternatives and sets them apart from the standalone member. `kvm`,
     `guestAndroid` and `guestAndroidSDV` carry it, and both integrated members
     select them. `eclipseSCORE`, not `hmiDisplay`, carries the difference from
     the AAOS-integrated member. Before the scope pull request re-points the
     trace, the owner decides whether the counterpart becomes both integrated
     alternatives or stays S-CORE Integrated.
4. **Shared realizations are read by intersection.** Decision 3 makes `kvm`,
   `guestAndroid` and `guestAndroidSDV` realize two alternatives: AAOS
   Integrated and S-CORE Integrated. So a configuration realizes the one
   alternative that all its selected choices with an alternative
   correspondence have in common. A configuration with no such alternative,
   or with more than one, is not admitted. With one alternative per choice,
   as today, both readings admit the same configurations.
5. **The common content stays common.** The five common contents of ADR 0014
   stay common to the three members. They are Vehicle-Target AEBS, Autoware,
   the Linux/ROS 2 Autoware runtime, the current sensing baseline and
   protected emergency-command-path independence. ADR 0026 adds a sixth, an
   HMI display. The S-CORE member runs Autoware on Linux on the main side
   (C011). It keeps the AEBS emergency intervention command path inside the
   Linux host, outside the integration layer (ASM-MW-028). "Common" is a
   scope classification, not evidence about that content. REQ-MW-006,
   GAP-MW-029 and GAP-MW-033 stay open.
6. **The role decides, not the software identity.** In the S-CORE member, the
   HMI application in the AAOS SDV guest is System 1 content. It is part of the
   member product, outside the system of interest of INC-MW-011. INC-AEBS-010
   classifies the same visualization application as System 2 instrumentation,
   in an instrumented specialization of the AAOS-integrated member. Both
   classifications hold, because the role of an element in its product decides
   its classification. Visualization instrumentation stays an excluded System 2
   concern. INC-MW-011 assumes that this HMI application is an informational
   display, not the AEBS driver warning (ASM-MW-024). That is an assumption of
   the increment about the application it reuses, not a scope decision about
   the display of the member. Whether the display of this member also gives the
   AEBS driver warning of REQ-AEBS-002 is open: ADR 0026 leaves what a display
   shows to the AEBS requirements and architecture, and this record does not
   decide it either. If the AEBS requirements put the driver warning on this
   display, ASM-MW-024 and the read-only HMI path are reopened in INC-MW-011.
7. **A second scope decision record, validated.** The governed scope records
   this decision in a second `ProductLineScopeDecisionRecord` that governs
   the scope, like the initial record and with its decision authority. Today
   the validator checks only `initialAEBSProductLineScopeDecision`, so it
   learns the second record. Its tables learn the third member, the third
   alternative, the new derived realization and the smaller reference-only
   set. The semantic tests change with them, including the test that refuses
   a third member.
8. **Acceptance before the proof.**
   - **Accepted.** The owner accepted this record on 2026-11-13. This replaces
     the staged acceptance of the draft (owner decision of 2026-10-21). Under
     it, the owner was to accept or reject the record in phase 12, with the
     realization coverage of phase 8 and the retained evidence of the phase-10
     runnable proof as inputs.
   - **Membership and evidence.** Membership stays independent of evidence
     status, as ADR 0014 says. The staging was the owner's choice for this
     member, not a rule. The runnable proof stays the phase-10 obligation of
     INC-MW-011. It is evidence about the member, not a condition of its
     membership.
   - **What happens now.** The S-CORE configuration, MW-CONFIG-002, stays
     valid. When the scope pull request lands, it is admitted, and the
     configured product that phase 9 adds for it specializes the new member
     definition, as the AAOS-integrated configured member does. Until then
     it specializes no member-product type. The scope model, its validator,
     the admission rule and the receipts change in the pull requests that
     the Consequences name. Phase-10 evidence binds to the configuration
     identity MW-CONFIG-002.
   - **On a failed proof.** The member stays a member until a later scope
     decision removes it under the ADR 0014 change control. Removing it
     takes a withdrawal record, a scope edit and a release. The ADR 0022
     note on the guest side does not depend on this record.

The scope pull request takes the final names from the
[naming conventions](../naming/naming-conventions.md). These proposals follow
the names of the AAOS-integrated elements:

| Element                | Proposed name                                |
| ---------------------- | -------------------------------------------- |
| Member definition      | `SCOREIntegratedAutowareAEBSReferenceMember` |
| Portfolio part         | `scoreIntegratedAutowareAEBSReferenceMember` |
| Alternative definition | `SCOREIntegratedVehiclePlatformIntegration`  |
| Alternative            | `scoreIntegrated`                            |
| Derived realization    | `scoreIntegratedExecutionDomainTopology`     |
| Scope decision record  | `scoreIntegratedMemberScopeDecision`         |

### Change control

| Item of the ADR 0014 change control       | Met by                           |
| ----------------------------------------- | -------------------------------- |
| 1. A stakeholder or mission driver        | The INC-MW-011 problem statement |
| 2. A named planned member and owner       | Decision 1                       |
| 3. Common, variable and derived elements  | Decisions 2 to 6                 |
| 4. A justified lifecycle binding          | Decision 2: Development          |
| 5. A reviewed scope decision              | This record, accepted 2026-11-13 |
| 6. The scope model and semantic tests     | Decision 7, in the scope PR      |

The problem statement names its stakeholders, among them the product-line
engineer, the system architect and the open-source reviewer. The driver is
their problem, not the S-CORE configuration that already exists. ADR 0014
calls repository abundance, implementation availability, a generated
projection or a benchmark result insufficient.

### Clause changes at acceptance

Clauses are quoted.

**Superseded** (ADR 0014):

- "The initial DE4SDV AEBS product line contains exactly these planned
  reference members": the portfolio has three members (decision 1).
- "The only admitted first-scope product variability is Vehicle Platform
  Integration Mode, with exactly two alternatives": it stays the only one,
  with three alternatives (decision 2).
- "Apollo, Openpilot, Eclipse S-CORE, AUTOSAR Adaptive, Automotive Grade
  Linux, QNX/QVM, ACRN, and similar alternatives remain reference-only or
  deferred": Eclipse S-CORE leaves the list (decision 3).

**Amended:**

- ADR 0014: "The following are derived from Vehicle Platform Integration
  Mode and are not independently selectable product features", as ADR 0022
  amends it. The ADR 0022 note on the guest side (2026-10-22) applies it to
  the guest groups and to the partner role of `middleware`. The list of the
  clause gains the S-CORE two-domain topology (decision 3).
- ADR 0014: "“Common” means common within these two governed planned members":
  within the three governed planned members (decision 5). It still does not
  mean permanently common to DE4SDV.

**Decided here, though left open earlier:**

- ADR 0014 non-decision "make Apollo or another reference alternative
  selectable", read as "admitted" (ADR 0022), for Eclipse S-CORE only.

**Retained:**

- ADR 0014: membership is independent of local increment, configuration,
  implementation and evidence status.
- ADR 0014: the Development binding, and no later product-decision binding.
- ADR 0014: the common content (decision 5), which a future member decision
  can still reopen. ADR 0026 adds the HMI display to it.
- ADR 0014: "System 2 engineering environments, CI runners, simulations,
  benchmarks, evidence campaigns, and visualization instrumentation remain
  outside System 1 product variability" (decision 6).
- ADR 0014: the change control, which this record follows.
- ADR 0022: PLEML is the configuration-validity authority, the governed
  scope is the admission authority, and the adapter is a derived
  realization.

### Alternatives

- **Admit the member before the proof.** ADR 0014 allows it, because
  membership is independent of evidence status. On 2026-10-21 it was not
  chosen: a failed proof would then need a withdrawal record, a scope edit
  and a release, and GAP-MW-035 and GAP-MW-038 make that risk real. On
  2026-11-13 the owner accepted the record before the proof all the same,
  and that cost now applies (decision 8).
- **Staged acceptance in phase 12.** The path of the draft (owner decision
  of 2026-10-21): no scope change before the proof, so a failed proof costs
  only a rejected draft. The acceptance of 2026-11-13 replaced it.
- **Keep Eclipse S-CORE reference-only.** The system of interest of
  INC-MW-011 is then part of a member product that never becomes one, and
  the problem statement stays open.
- **A second admitted variability, vehicle-level middleware.** It admits
  unplanned combinations, for example Standalone with Eclipse S-CORE. It
  also needs admission per variation point.
- **Replace the AAOS-integrated member.** It drops a governed member with the
  closed INC-MW-010 lineage.
- **A second product line.** It duplicates the scope machinery and still
  shares the same feature model.
- **Eclipse S-CORE as an admitted alternative without a member.** ADR 0014
  makes an alternative selectable only for a planned member that requires
  it.
- **The S-CORE member as a variant of AAOS Integrated.** The two members
  differ in the middleware that Autoware integrates with. One alternative
  cannot characterize both members. The draft also named the HMI display as
  a difference; ADR 0026 makes the display common to both.

## Consequences

Benefits:

- **A judgeable option.** Eclipse S-CORE gets a governed member. Reviewers
  can then judge it through the same feature model, receipts and admission
  as the other members.
- **Exact admission.** Each alternative characterizes one member. Unplanned
  combinations, such as Standalone with Eclipse S-CORE, stay not admitted.
- **The requirements follow the member.** Under rule 5 of the increment
  workflow, the INC-MW-011 requirements vary with `autoware` and
  `eclipseSCORE`. So they apply to the S-CORE member and to no other
  governed member. The HMI-path requirements also vary with `hmiDisplay`,
  through the dependencies that phase 9 adds. Once every member selects the
  display (ADR 0026), those dependencies set no member apart:
  `eclipseSCORE` alone keeps the HMI-path requirements to the S-CORE member.

Costs and risks:

- **A failed proof costs a withdrawal.** The record is accepted before the
  runnable proof. If the proof fails and the owner removes the member, that
  takes a withdrawal record, a scope edit and a release. GAP-MW-035 and
  GAP-MW-038 can still stop the proof. The staging of the draft would have
  cost only a rejected draft.
- **Follow-up work.**
  - An implementation pull request changes the admission rule first (decision
    4). It keeps the reviewed verdicts; if a reason text changes, it refreshes
    the receipts offline.
  - One scope pull request then changes the scope model, the validator and its
    tests, the correspondences and the CLS-MW-004 trace. The receipts, the
    projection headers, the Gate C review record and the product-line docs
    follow. So do the privileged Syside validation of the scope model and,
    after the merge, a privileged ingestion of the served model. The same pull
    request can carry the scope change of ADR 0026.
  - `hmiDisplay` drops `#UnassignedBindingTime` and binds during Development,
    as common content of every member (ADR 0026), not with an alternative. It
    then corresponds to common content, and some configurations leave it out,
    so it leaves the table of features that distinguish no member yet, as
    `autoware` and `linux` are not in it.
  - ADR 0014 gets a marked note and stays `Accepted`.
  - A release follows with the INC-MW-011 baseline.
- **A third member to keep.** Every later feature-model change must keep
  three members admitted. A change to the shared Android/KVM topology
  affects two members.
- **A young upstream.** The member depends on a pre-1.0 S-CORE baseline
  (ASM-MW-021). The cross-domain HMI path can depend on an S-CORE component
  that has no release yet (GAP-MW-036). GAP-MW-035 and GAP-MW-038 can still
  stop the runnable proof. Contact with the S-CORE maintainers is planned
  before acceptance (owner decision of 2026-10-22).

## Non-decisions

This ADR does not:

- change the scope model, its validator, the admission rule or a receipt by
  itself: the pull requests that the Consequences name do that;
- make the runnable proof a condition of membership;
- choose the transport of the cross-domain HMI path;
- decide whether the HMI display of the S-CORE member gives the AEBS driver
  warning (ADR 0026);
- set the success criteria of the runnable proof: the INC-MW-011
  requirements and phase 10 own them;
- fix the final names or the textual form of the scope change;
- add a second admitted variability or a later binding time;
- add a shared asset that implements the HMI display;
- make AUTOSAR Adaptive, Apollo, Openpilot or another reference alternative
  a planned member;
- reopen the INC-MW-010 baseline or its retained evidence;
- resolve the INC-AEBS-010 test-article discrepancy that phase 9 recorded;
- claim engagement with, or endorsement by, the Eclipse S-CORE project;
- claim that the member meets the S-CORE assumptions of use (GAP-MW-034);
- make any deployed-vehicle, production, safety, security, compliance,
  certification or homologation claim.

## Links

- [ADR 0004: Adopt ASELCM three-system framing](0004-adopt-aselcm-three-system-framing.md):
  the System 1 and System 2 roles of decision 6.
- [ADR 0014: Ratify the initial AEBS product-line scope](0014-ratify-initial-aebs-product-line-scope.md):
  the governed scope and its change control.
- [ADR 0022: Adopt PLEML as the product-line authority](0022-adopt-pleml-as-product-line-authority.md):
  validity and admission, the amended derived-realization clause and its
  note on the guest side.
- [ADR 0025: End SOME/IP in an SDV Core VM](0025-end-someip-in-an-sdv-core-vm.md):
  the guest side of this member, with an SDV Core VM and an IVI VM.
- [ADR 0026: An HMI display in every member product](0026-hmi-display-in-every-member-product.md):
  the common display of decisions 1, 2, 3 and 5, and the open question of
  decision 6.
- [Governed product-line scope](../../model-based-product-line-engineering/scoping/de4sdv_aebs_product_line_scope.sysml)
- [SDV feature model](../../model-based-product-line-engineering/feature-models/sdv_product_line.sysml)
- [S-CORE reference configuration](../../model-based-product-line-engineering/feature-configurations/middleware_autoware_score_reference.sysml)
- [PLEML feature models: admission](../product-line-engineering/pleml-feature-models.md#admission)
- [Gate C review](../product-line-engineering/gate-c-product-line-scope-review.md)
- [Platform-software living root (consolidated INC-MW-011)](../../textual-notation-of-model/packages/shared-assets/platform-software/platform_software_system.sysml)
- [BL-MW-011-P12 historical baseline record](../../configuration-management/baselines/bl-mw-011-p12.md)
- [S-CORE physical/software realization](../../textual-notation-of-model/packages/shared-assets/platform-software/platform_score_software_realization.sysml)
- [INC-AEBS-010 variability and configuration](../../textual-notation-of-model/packages/shared-assets/verification/aebs_visualization_variability_configuration.sysml)
- [Increment workflow, rule 5](../../methodologies/sysmod-sysmlv2/increment-workflow.md#method-rules-and-the-increment-workflow-model)
- [Migration plan, INC-MW-011 phase 9](../plans/2026-10-19-pleml-product-line-authority.md#10-inc-mw-011-phase-9)
