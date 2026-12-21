# Vehicle-target AEBS: logical design decisions and open contracts

**Draft review, INC-AEBS-006.** Can a physical realization rely on these
contracts? Check the [logical model](../../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_logical_architecture.sysml)
for structure, exchanges, state ownership and allocations. Its SAF conceptual
views show where one action needs several owners. A named exchange is not a
complete schema, even when the item already has attributes.

## Decisions and alternatives

- `DEC-AEBS-LOG-001`: Use a decomposed, rule-based first realization. Separate
  path prediction and target relevance from risk evaluation. This keeps
  interfaces, failures and evidence visible when assessing the Autoware fit.
- `DEC-AEBS-LOG-002`: An integrated policy is a decomposition alternative.
  Learned and hybrid mechanisms are separate alternatives to rules. Do not
  create a SysML variation without a concrete second realization. Driver
  override, health supervision, emergency-state retention, degradation, and
  evidence recording remain independent of the primary collision-risk
  mechanism. A later integrated or learned realization may not erase these
  responsibilities.
- `DEC-AEBS-LOG-003`: `EmergencyInterventionRequest` traces to, but does not
  specialize, `EmergencyBrakingCommand`. The request carries no command,
  engagement or lighting semantics. Only an affirmative arbitrated decision
  initiates the request. Retention is separate from the decision. Emergency
  supervision, vehicle-command arbitration, vehicle interfacing and brake
  actuation belong to physical realization.
- `DEC-AEBS-LOG-004`: Keep middleware physical. Autoware's ROS 2/DDS runtime
  and candidate platform services such as S-CORE or Android SDV/AAOS are not
  interchangeable. Their adapters are not logical components.

Driver override, emergency intervention and vehicle control are safety-control
services. Vehicle state, target observation, lifecycle and operating mode,
health and diagnostics, warning and HMI, and evidence and persistency are
platform services.

A physical realization shall not insert an unverified HLOS or generic
vehicle-platform middleware into the emergency-control path.

## Open decisions by owner

The gaps do not block conceptual decomposition. The state dimensions are
independent, not mutually exclusive. The contracts below remain incomplete.
Their missing semantic content must be resolved before the affected interfaces
can become a physical-realization baseline.

- `CollisionRiskEvaluation` (`GAP-AEBS-LOG-001`): Quantify thresholds, braking
  assumptions, activation timing and operating ranges.
- `DriverWarningManagement` (`GAP-AEBS-LOG-002`): Define modality, timing,
  escalation and observability independently of intervention and override.
- `InterventionDecisionAndArbitration` (`GAP-AEBS-LOG-003`, `GAP-AEBS-LOG-008`):
  Define override qualification, duration, priority and release. The opaque
  `AEBSOperatingContext` needs eligibility and inhibition facts and value
  domains. It carries neither lifecycle nor availability.
- `EmergencyInterventionCoordination` (`GAP-AEBS-LOG-004`): Establish
  retention criteria and release authority.
- `HealthAndDegradationSupervision` (`GAP-AEBS-LOG-005`): Set the policy for
  missing, stale, inconsistent and failed inputs. This is the sole owner of
  valid, degraded and unavailable operation.
- `EvidenceRecording` (`GAP-AEBS-LOG-006`): Define event schema, timing,
  storage, retention and acceptance criteria.
- `EgoPathPrediction` (`GAP-AEBS-LOG-009`, `GAP-AEBS-LOG-010`): The opaque
  `PredictedEgoPath` needs a horizon, frame, validity, timing, uncertainty and
  representation. Speed and longitudinal acceleration alone do not justify
  prediction. Resolve pose, frame, timestamp, validity and heading or curvature
  for `VehicleMotionState`, or justify a straight-line assumption.
- `TargetProcessing` (`GAP-AEBS-LOG-011`): Distance and time gap alone do not
  justify path-relative selection. Resolve target identity, extent, frame,
  timestamp and validity for `ForwardTargetState`. Establish lateral relevance
  or justify an in-path assumption.
- `VehicleTargetAEBSLogicalSystem` (`GAP-AEBS-LOG-012`): Define lifecycle
  triggers, guards and the source contract.
- `StateAcquisitionAndNormalization` (`GAP-AEBS-LOG-013`): The opaque
  `ObservationHealthStatus` needs freshness, consistency, validity, timing and
  aggregation rules for observations. It does not carry AEBS availability.

`GAP-AEBS-LOG-007` **deferred** to physical realization (INC-AEBS-007/008):
select providers and adapters for vehicle state, target observations,
lifecycle, HMI, diagnostics and persistency. The [source review](aebs-physical-software-realization.md)
does not close these contracts or establish compliance.
