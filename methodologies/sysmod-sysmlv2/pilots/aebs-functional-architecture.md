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

## Open review questions

- `GAP-AEBS-FUNC-001` and `GAP-AEBS-FUNC-002`: Review vehicle-motion units,
  sampling and operating limits. Establish target type, observation source,
  relative distance and relative speed assumptions.
- `GAP-AEBS-INT-010`: Should motion and target observations become functional
  inputs? Acquisition is internal here. External observations in the
  [logical model](../../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_logical_architecture.sysml)
  do not settle sensor ownership.
- `GAP-AEBS-FUNC-003` and `GAP-AEBS-INT-003`: Collision risk is an internal
  assessment. The threshold, time-to-collision criterion and activation
  logic remain open.
- `GAP-AEBS-FUNC-004` and `GAP-AEBS-INT-004`: Review the warning request,
  modality, timing and observability with the HMI provider. Obstacle warning
  and type are observations, not proof of presentation. The catalogue lists
  undefined, cross traffic and blind spot, but no forward-collision value.
  An emergency-stop diagnostic does not establish a driver warning either.
- `GAP-AEBS-FUNC-005` and `GAP-AEBS-INT-005`: Distinguish the braking request
  from EBA engagement and brake-light status. Review command authority,
  priority, arbitration and the proposed command extension. The chain does not
  actuate the brakes.
- `GAP-AEBS-FUNC-006` and `GAP-AEBS-INT-006`: Distinguish observed driver input
  from the internal override decision. Review conscious versus unconscious
  input, threshold, duration and suitability for upstream VSS.
- `GAP-AEBS-FUNC-007` and `GAP-AEBS-INT-007`: Which EBA, ABS and AEBS-specific
  errors affect safe operation? The chain monitors status. The failure model
  and aggregation rules remain open.
- `GAP-AEBS-FUNC-008` and `GAP-AEBS-INT-008`: Review the failure indication
  request with HMI and diagnostics providers. Decide whether to propose a
  standard signal.
- `GAP-AEBS-FUNC-009` and `GAP-AEBS-INT-009`: An event is not persistent
  evidence. Review schema, log destination, timing, retention and suitability
  for upstream VSS.

## Reviewing a signal proposal

Start at `AEBSSignalCandidates` in the [physical model](../../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_physical_software_realization.sysml).
Follow the dependency from the candidate to its conceptual field. A shared
candidate does not imply equal values. VSS hierarchy specifies neither
architecture topology nor implementation ownership.

Review field use separately from item flow. The warning flag and risk
assessment inform warning, override, braking and event recording. The warning
type is for warning and recording, not an override or braking criterion.
Within the warning request, the flag and type are observations for the
recorder. Only the warning command targets the HMI. Likewise, distinguish
the command to the braking subsystem from engagement and lighting status
for the braking and lighting subsystems and the recorder.

The [extension proposals](aebs-functional-interfaces.yaml) give reviewers
priorities and reasons, not upstream acceptance. The [simulation map](aebs-simulation-deployment/vss-simulation-realization.yaml)
identifies the pinned libraries and describes proposed transformations or gaps.
Neither record establishes a deployed interface or an accepted signal mapping.
Review the interface semantics before accepting a realization.

This review selects no sensor package or evidence level. It establishes no
calibration, braking performance, evidence sufficiency, regulatory compliance,
certification, homologation or type approval.
