# Vehicle-target AEBS: functional and interface review

**Draft review, INC-AEBS-004 and INC-AEBS-005.** Which observations and
requests can cross the functional boundary, and what remains undecided?
Use the [functional model](../../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_functional_architecture.sysml)
for the actions, their order, item flows and typed ports. Follow
`VehicleTargetAEBSFunctionalChain` to the performed flow. Its parameters
bind to port items. They are not additional producer-to-consumer flows.

The [vehicle requirements](../../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_needs_requirements.sysml)
trace to that behavior. The [assurance requirements](../../../textual-notation-of-model/packages/shared-assets/verification/aebs_assurance_needs_requirements.sysml)
assign trace maintenance to the engineering team, not the vehicle recorder.
`REQ-AEBS-006` constrains the full slice: common-capability, feature-candidate,
and native variation/variant classifications must remain explicit.

Check the open questions on each item definition. For example, compare
`DriverOverrideInput` with `DriverOverrideDecision`. Then inspect
`AcquireVehicleAndTargetState` before treating an observation as an input
from an external sensor. Follow the [logical design](aebs-logical-architecture.md)
to see how it uses those observations.

## Reviewing a signal proposal

Start at `AEBSSignalCandidates` in the [physical model](../../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_physical_software_realization.sysml).
Follow the dependency from the candidate to its conceptual field. A shared
candidate does not imply equal values. VSS hierarchy specifies neither
architecture topology nor implementation ownership.

Check field use separately from item flow. For example, which fields in
`CollisionRiskAssessment` can affect braking? Which fields in
`DriverWarningRequest` reach the driver?

The [extension proposals](aebs-functional-interfaces.yaml) give reviewers
priorities and reasons, not upstream acceptance. The [simulation map](aebs-simulation-deployment/vss-simulation-realization.yaml)
identifies the pinned libraries and describes proposed transformations or gaps.
Neither record establishes a deployed interface or an accepted signal mapping.
Review the interface semantics before accepting a realization.

This review selects no sensor package or evidence level. It establishes no
calibration, braking performance, evidence sufficiency, regulatory compliance,
certification, homologation or type approval.
