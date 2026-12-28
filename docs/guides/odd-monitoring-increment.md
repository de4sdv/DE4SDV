# Operational Design Domain monitoring increment (`INC-ODD-001`)

[INC-DRIVING-002](driver-assistance-increment.md) (`BL-DRIVING-002-P11`)
evaluated a camera-only driver-assistance candidate (VisionPilot on Eclipse
S-CORE with AAOS SDV) in closed-loop simulation. That baseline recorded
operating limits only as prose in an open known limit
(`gapDeclaredOperatingConditions`). `INC-ODD-001` frames a restrictive SysML
v2 ODD specification over a European divided highway corridor. It also frames a
deterministic ASAM OpenODD 1.0.0 projection and an onboard runtime ODD monitor
on Eclipse S-CORE with AAOS SDV notification for one configuration.

**Status: baselined (Phase 11).** The baseline decision
(`oddMonitoringBaselineDecision`, `BL-ODD-001-P11`, owner decision of
2026-12-06) accepts the increment deliverables as a candidate. Those
deliverables are the Phase 0 to 10 model (`ODD-CONFIG-001`), the
pure-SysML-projected bench at `7ecb7ac8`, and retained campaign
`odd-live-20261206`. Campaign `odd-live-20261206` produced `21/21` runs and
`13/13` `pass` verdicts (`VC-ODD-001` to `VC-ODD-013`). The decision
establishes this highway ODD monitoring pattern as a candidate and does not
admit it to governed product-line scope; see
[Baseline (Phase 11)](#baseline-phase-11). No operational validation, hardware
sensor, on-road, safety, SOTIF, compliance or product-line admission claim
follows.

## Authoritative frame

The [ADAS/AD views](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md)
cover the System 1 design. The [verification views](../../textual-notation-of-model/packages/shared-assets/verification/VIEWS.md)
cover the cases and assurance argument. Only the `ODD-CONFIG-001` wrapper
remains in `features/odd`. Inspect `adas-ad` and `verification` for the
living model, not the closed increment.

Read the question, decision and scope below as history. The tag
`baseline/pre-mbple-consolidation-2026-12` preserves the charter and its
view. The [baseline record](../../configuration-management/baselines/bl-odd-001-p11.md)
identifies the executed inputs. The live bench keeps the role key
`sysml_framing` for compatibility. It points to `odd_monitoring_system.sysml`.

The current bench topology points to the shared files. For the
[baseline](../../configuration-management/baselines/bl-odd-001-p11.md),
read `configRoleDigests` in the retained `session_summary.json`.
Resolve each original path with `git show 7ecb7ac8:<repoPath>`.
The campaign used the pre-squash model export from `7d619309`.
The [merged revision](https://github.com/de4sdv/DE4SDV/commit/c2a550ecc6ec44533c41f0dc273200c1264ae91c)
has the same tree. Use it to check the nine original SysML inputs if your
clone lacks the pre-squash commit.
The thirteen `Pass (bounded)` results apply only to that campaign.
Moving the model did not run the bench or change the decision.

- [Highway monitor](../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_system.sysml):
  `DE4SDV_ODDMonitoringSystem` owns the boundary, integration assumptions,
  input limits, admission gap and stakeholder concerns. The needs and
  requirements refer to `oddComplianceMonitorSystem` in this package.
- [SysML operational context model](../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_operational_context.sysml):
  `DE4SDV_ODDMonitoringOperationalContext`, holding the operational context,
  `HighwayCorridorODD`, boundary flows, six scenarios (`SC-ODD-001` to
  `SC-ODD-006`) and `HighwayOperationalStates`.
- [SysML capability classification](../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_capability_classification.sysml):
  the Phase 3 empty feature-model delta and open scope decisions under ADR
  0014, ADR 0023 and ADR 0026.
- [SysML stakeholder needs and requirements](../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_needs_requirements.sysml):
  `DE4SDV_ODDMonitoringNeedsRequirements`, holding ten Phase 4 needs
  (`NEED-ODD-001` to `NEED-ODD-010`) and planned reviews (`SC-ODD-007` to
  `SC-ODD-016`). It also holds thirteen Phase 5 requirements (`REQ-ODD-001` to
  `REQ-ODD-013`) and table views.
- [SysML functional architecture](../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_functional_architecture.sysml):
  `DE4SDV_ODDMonitoringFunctionalArchitecture`, holding seven functions,
  eighteen allocations, `ODDMonitorComplianceStates`,
  `ODDMonitoringSystemProcess` and `ODDComplianceMonitorFunctionalBoundary`.
- [SysML logical architecture](../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_logical_architecture.sysml):
  `DE4SDV_ODDMonitoringLogicalArchitecture`, holding five logical elements,
  eleven connections, seven nested function allocations, one monitor
  assignment and three review views.
- [SysML physical and software realization](../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_physical_software_realization.sysml):
  `DE4SDV_ODDMonitoringPhysicalSoftwareRealization`, holding five plain
  SysML v2 software elements, five allocations and seven signal mappings. It
  also holds three requirement dependencies, two realization gaps
  (`GAP-ODD-001`, `GAP-ODD-002`) and three review views.
- [SysML variability and configuration](../../textual-notation-of-model/packages/features/odd/odd_monitoring_variability_configuration.sysml):
  `DE4SDV_ODDMonitoringVariabilityConfiguration`, holding the configured
  product `ODD-CONFIG-001`, receipt binding, central-computer bindings,
  inherited gap traces and two Phase 9 review views.
- [SysML verification and evidence](../../textual-notation-of-model/packages/shared-assets/verification/odd_monitoring_verification_evidence.sysml):
  `DE4SDV_ODDMonitoringVerificationEvidence`, holding thirteen verification
  cases (`VC-ODD-001` to `VC-ODD-013`) and twenty-two retained evidence records
  (`EVID-ODD-001` to `EVID-ODD-022`). It also holds the assurance structure,
  two Phase 10 review views, the System 2 bench runtime model and
  `GAP-ODD-003`.
- [Retained evidence bundle (`odd-live-20261206`)](../../implementation/odd-monitoring-bench/evidence/odd-live-20261206/README.md):
  verdicts, twenty-one-run metrics, static inspection and OpenODD reproduction
  records, and `570` raw archive SHA-256 digests at commit `7ecb7ac8`.
- [Preceding baseline (`INC-DRIVING-002`)](driver-assistance-increment.md):
  the `BL-DRIVING-002-P11` baseline and open operating-conditions gap
  (`gapDeclaredOperatingConditions`) that this increment builds on.
  The ODD assumption refers to the shared VisionPilot candidate. The
  [historical decision](../../configuration-management/baselines/bl-driving-002-p11.md)
  records S1. Its verdicts do not verify any ODD requirement.
- [Reusable Operational Domain types](../../textual-notation-of-model/packages/architecture/operational_domain.sysml):
  `DE4SDV_OperationalDomain`, providing technology-independent ISO 34503 OD
  attribute types, COD observability metadata and fail-closed compliance
  states.
- [Configuration views](../../textual-notation-of-model/packages/features/odd/VIEWS.md):
  the selected platform layers and their assembly with the monitor.
- [Upstream provenance](../../textual-notation-of-model/packages/features/odd/upstream.md):
  the standards and research provenance record for the ODD folder.

Orkun Yilmaz owns the increment. One identity (`INC-ODD-001`) covers phases 0
to 11. A readiness probe comes before the architecture rests on what it tests,
and later phases wait for a further decision of the owner.

## The engineering question

> Take a restrictive SysML v2 ODD specification over measurable Operational
> Domain (OD) attributes for a European divided highway corridor, projected
> deterministically to ASAM OpenODD 1.0.0. Run an onboard runtime ODD monitor
> on the Eclipse S-CORE path alongside the INC-DRIVING-002 camera-only
> candidate in closed-loop highway scenarios. Does the monitor classify the
> Current Operational Domain (COD) and inhibit engagement when initially
> outside the ODD? Does it detect runtime ODD exits and stale or unavailable
> observations fail-closed within bounded simulation-time deadlines? Does it
> trigger a bounded fallback without altering the protected AEBS path, and
> publish ODD state and exit cause to the AAOS SDV guest? The model holds no
> formal ODD predicates, no compliance-state deadlines and no fail-closed
> observation criteria. Phase 5 derives the increment's requirements from Phase
> 4 stakeholder needs and from gapDeclaredOperatingConditions of
> INC-DRIVING-002. A measured pass or fail for each requirement across in-ODD,
> inhibition, exit, sensor-loss and recovery scenarios in reproducible
> simulation answers this. A prose operating-conditions note or an informal
> sunny-day run does not.

The increment supports one decision: whether the SysML v2 ODD specification,
ASAM OpenODD 1.0.0 projection and runtime ODD monitor meet their requirements
in closed-loop simulation. If they do, they establish DE4SDV's reusable ODD
modeling and monitoring pattern. Multi-member ODD variability, ML
out-of-distribution monitoring, lateral Minimal Risk Maneuver control, hardware
sensor calibration and ADR 0014 scope change control stay for later increments.
Otherwise, decide whether the pattern needs named specification or architecture
changes, or does not advance. The decision rests on executed cases with a pass
or a fail for each requirement across in-ODD, out-of-ODD, boundary-exit and
sensor-loss scenarios. A fail stays a recorded result and is no reason to
loosen an ODD bound, deadline or scenario until the monitor meets it.

## What the increment judges

| In scope | Out of scope |
| --- | --- |
| Restrictive SysML v2 ODD specification for the INC-DRIVING-002 candidate on a geofenced European divided highway corridor. It covers DE4SDV_OperationalDomain OD attributes (roadway class, lane markings, zone status, precipitation, visibility, illumination, ego speed) and perception health preconditions. Each bound declares an observability source and exit strategy. | Exhaustive modeling of ISO 34503 or ASAM OpenODD 1.0.0 attributes beyond the bounded measurable subset bound to requirements and verification cases in this increment. |
| Deterministic projection from SysML v2 to ASAM OpenODD 1.0.0 artifacts, monitor ruleset configuration and scenario tables. No hand-edited parallel ODD specification copy exists. | Machine-learning out-of-distribution (OOD) monitoring, out-of-model-scope (OMS) monitoring and onboard vision-language ODD perception. These stay candidates for later increments or offline System 2 dataset auditing. |
| Onboard runtime ODD monitor on Eclipse S-CORE evaluating COD samples into fail-closed states (inODD, boundaryWarning, outOfODD, unknownFailClosed). It gates pre-activation, triggers bounded fallback on exit or stale inputs, and keeps the protected AEBS path independent. | Driver attention monitoring, hands-on-wheel supervision, takeover readiness scoring and driver override ergonomics. |
| Publication of ODD compliance state, activation inhibition reason and runtime exit cause over Eclipse S-CORE to AAOS SDV, distinct from the independent AEBS collision warning. | Full Minimal Risk Maneuver (MRM) lateral lane-change planning to a highway shoulder beyond a bounded fallback or disengagement trigger; candidate for a later increment. |
| Measured pass or fail verdicts for at most thirteen requirements across in-ODD, inhibition, exit, sensor-loss and recovery scenarios in highway simulation. Each verdict binds to the projected ODD specification, monitor configuration, scenarios, simulator build and commit revision. | Any change to the protected Autoware AEBS application, its emergency command path independence or its verification criteria. |
| | Multi-member ODD product-line comparison (such as camera-only versus LiDAR-plus-camera envelopes) and governed product-line scope admission under ADR 0014; candidate for a later increment. |
| | On-road vehicle operation, physical meteorological or perception sensor hardware calibration and hardware-in-the-loop timing characterization. |
| | Any safety case, ASIL allocation or SOTIF release argument. Any ISO 26262, ISO 21448, ISO/PAS 8800, ISO 34503, ASAM OpenODD, UNECE R152 or ADS compliance, homologation, type approval or certification claim. |

## Concerns (Phase 1)

A verdict is only useful if it answers the questions of the people who rely on
it. Phase 1 names one concern per question of the in-scope items, held by the
parties whose interest it states. The vehicle occupants and the road users hold
their own concern beside the engineering roles. Each concern uses the SAF
concern type that asks its question. The seven concerns belong to the monitor.
Each answering viewpoint frames its concern directly.

- **Highway driving envelope, operational part:**
  `oddHighwayAvailabilityConcern`. Automated highway driving assistance engages
  only inside its declared highway corridor and operating conditions. The
  vehicle withdraws assistance predictably when conditions leave that envelope
  or observations stop, and informs the occupant why. No on-road, safety, SOTIF
  or product-line admission claim follows from it. Operational capability;
  vehicle occupants and road users. Answered by the operational story of
  Phase 2.
- **Highway operational states and permitted processes:**
  `oddOperationalStateConcern`. Which operational states govern highway
  operation across roadway, lane markings, zone, weather, visibility,
  illumination and speed. Which operational processes each state allows, and
  which operational states follow an operating-condition change. No safety or
  SOTIF argument follows from it. Operational state; systems engineers and
  safety experts. Answered by the operational state view of Phase 2.
- **Fail-closed monitor modes and dependent functions:**
  `oddFailClosedMonitorStateConcern`. Which fail-closed compliance states
  govern the runtime monitor, independent of the realizing platform. Which
  monitor functions depend on each state, covering engagement gating,
  stale-input handling, fallback triggering and recovery hysteresis. No safety
  or SOTIF argument follows from it. System state; safety experts and systems
  engineers. Answered by the system state view of Phase 6.
- **Boundary observations, fallback and driver notifications:**
  `oddBoundaryObservationExchangeConcern`. Which external entities exchange
  operating-condition observations, health metadata, activation requests,
  fallback triggers and driver notifications. How onboard observable inputs
  stay distinct from external world-state feeds, and how ODD notifications stay
  distinct from collision warnings. No on-road or safety claim follows from it.
  System context exchange; systems engineers and safety experts. Answered by
  the system process of Phase 6.
- **Runtime monitor structure on the reused configuration:**
  `oddMonitorRealizationStructureConcern`. Which physical and software elements
  realize the runtime ODD monitor on the reused `INC-DRIVING-002`
  configuration, and which element loads the projected ruleset. System 2
  projection scripts and simulation enablers stay outside this System 1
  structure. Multi-member ODD variability and governed product-line scope
  admission stay outside this increment. No hardware sensor or on-road claim
  follows from it. Physical structure; system architects and product-line
  engineers. Answered by the physical structure definition of Phase 8.
- **Eclipse S-CORE monitoring and AAOS SDV notification path:**
  `oddScoreMonitorAndNotificationPathConcern`. Which physical roles exchange
  COD observations, engagement gates and fallback triggers over Eclipse S-CORE.
  How ODD state, inhibition reason and exit cause reach AAOS SDV. That path
  keeps ODD notifications separate from the independent AEBS collision warning
  and keeps the protected AEBS path unaltered. No hardware sensor or on-road
  claim follows from it. Physical internal exchange; system architects and
  systems engineers. Answered by the view of the claimed path in Phase 8.
- **Projected ODD parity and requirement verdicts:**
  `oddVerdictAndProjectionAssuranceConcern`. Each requirement carries a
  measured pass or fail verdict across in-ODD, inhibition, exit, sensor-loss
  and recovery scenarios. Each verdict binds to the SysML-projected ASAM
  OpenODD 1.0.0 artifact, monitor ruleset, scenario table, simulator build and
  commit revision, with no hand-edited parallel ODD copy. Every measured result
  holds for simulated driving on `Town06_Opt` and one configuration only. No
  hardware sensor, on-road, safety, SOTIF or product-line admission claim
  follows. Argumentation assurance; product-line engineers and verification
  engineers. Answered by the argumentation assurance view of Phase 10.

The Phase 1 gates check that each concern has native stakeholders and a frame,
and that one concern is not the boundary concern. They do not judge whether the
stakeholder, risk and viewpoint coverage is adequate; review does.

## Operational context, story and states (Phase 2)

Phase 2 draws the boundary that Phase 0 states and does not move it. One
operational context (`oddMonitoringOperationalContext`) holds the runtime ODD
monitor (`ODDComplianceMonitorSystem`) as a black box. Eight System 1 roles sit
around it:

- `HighwayCorridorEnvironment` (`highwayCorridor`): the European divided
  multi-lane highway corridor where operating conditions evolve.
- `EnvironmentalConditionSource` (`environmentalConditionSource`): external
  role supplying roadway class, authorized zone, precipitation, visibility and
  illumination observations (`gapODDObservabilityOracleVsOnboard`).
- `SubjectVehicle` (`subjectVehicle`): vehicle whose sensing supplies ego
  speed, lane-marking state and perception health.
- `DriverAssistanceSystem` (`driverAssistanceApplication`): the
  `INC-DRIVING-002` candidate gated by the monitor.
- `SCORECommandAndWarningPath` (`scorePath`): Eclipse S-CORE path carrying
  gates, exit triggers and ODD status requests.
- `AAOSSDVGuestExecutionDomain` (`aaosSDVGuest`, owning
  `ODDStatusPresentation`): guest presenting ODD status distinctly from the
  AEBS collision warning.
- `ProtectedAEBSPath` (`protectedAEBSPath`): independent protected emergency
  braking path outside the monitor boundary and unaltered by it.
- `Driver` (`driver`): human driver requesting highway assistance and receiving
  ODD notifications.

System 2 enablers stay in `oddMonitoringVerificationEnvironment`. Beside the
context, `highwayCorridorODD` (`HighwayCorridorODD`) declares eight qualitative
`ODDAttributeConstraint` bounds and `highwayCurrentOperationalDomain` anchors
runtime COD evaluation.

The operational story (`oddMonitoringStory`) includes six highway scenarios:

- `SC-ODD-001` (`driveWithinDeclaredHighwayEnvelope`): nominal in-envelope
  highway engagement and operation.
- `SC-ODD-002` (`inhibitEngagementOutsideHighwayEnvelope`): pre-activation
  inhibition when operating conditions lie outside the envelope.
- `SC-ODD-003` (`exitEnvelopeOnWeatherOrIlluminationChange`): runtime
  precipitation, visibility or illumination departure with bounded exit.
- `SC-ODD-004` (`exitEnvelopeOnSpeedOrZoneBoundary`): runtime speed-ceiling or
  authorized-zone boundary exit with driver notification.
- `SC-ODD-005` (`failClosedOnUnavailableOrStaleObservations`): fail-closed
  inhibition or exit when required observations turn stale or unavailable.
- `SC-ODD-006` (`recoverEligibilityAfterReturnInsideEnvelope`): stable
  eligibility recovery after conditions return inside the envelope.

`HighwayOperationalStates` defines four solution-independent operational states
(`insideDeclaredEnvelope`, `approachingEnvelopeBoundary`,
`outsideDeclaredEnvelope`, `operatingConditionsUnobserved`). Internal monitor
modes stay deferred to Phase 6.

Three Phase 2 views publish this slice: `oddMonitoringOperationalContextView`
(`oddMonitoringContextConcern`), `oddMonitoringOperationalStoryView`
(`oddMonitoringStoryConcern` and `oddHighwayAvailabilityConcern`) and
`oddOperationalStateTableView` (`oddMonitoringOperationalStateConcern` and
`oddOperationalStateConcern`). No hardware sensor, on-road, safety, SOTIF,
compliance or product-line admission claim is made.

## Capability classification (Phase 3)

The increment adds no characteristic that distinguishes member products. Its
[capability classification](../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_capability_classification.sysml)
records no feature candidate and no deferred scope. Core elements are common
by default and get no record.

- **Highway ODD specification and runtime monitor:** `HighwayCorridorODD` and
  `ODDComplianceMonitorSystem` serve one configuration. Neither the bounds
  nor the fallback behavior distinguish planned members.
- **Operational context roles and flows:** `HighwayCorridorEnvironment`,
  `EnvironmentalConditionSource`, `SubjectVehicle`, `Driver` and the untyped
  Phase 2 boundary items frame one monitor (`gapODDObservabilityOracleVsOnboard`).
  They are operational context roles, not selectable member features.
- **Reused application, platform and HMI features:** `DriverAssistanceSystem`
  (`visionPilot`), `SCORECommandAndWarningPath` (`eclipseSCORE`) and
  `AAOSSDVGuestExecutionDomain` (`guestAndroidSDV`) are features of the feature
  model. `ODDStatusPresentation` uses the common HMI display (`hmiDisplay`,
  `driverHMIDisplay` under ADR 0026). This increment changes no feature.
- **Protected AEBS path:** Vehicle-Target AEBS, protected emergency command
  path independence and the HMI display stay common (ADR 0014, ADR 0023,
  ADR 0026). ODD notification does not change `ProtectedAEBSPath`.
- **States, scenarios, projection and verification environment:**
  `HighwayOperationalStates` and `SC-ODD-001` to `SC-ODD-006` frame behavior
  that Phase 5 specifies and Phase 10 judges. Projection scripts, verdicts
  and the simulation bench (`oddMonitoringVerificationEnvironment`) stay
  System 2 enablers outside product variability.
- **Scope decisions** (`gapODDProductLineAdmissionOpen`): a future ADR 0014
  scope decision may treat runtime ODD monitoring as common content or as an
  optional feature. A decision on multi-member ODD envelopes remains open.
  This increment admits nothing.

The one blocking check of Phase 3 evaluates the characteristics recorded. This
phase records none, so the historical Method Check reports Phase 3 as
vacuous. Review judges the classification.

## Stakeholder needs (Phase 4)

The [stakeholder needs](../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_needs_requirements.sysml)
state ten singular expectations of the runtime ODD monitor. Each need is held
by the parties the monitor serves and leads its source with the Phase 1
concern it comes from. Each need carries one planned stakeholder review on its
Phase 2 scenarios, run by the roles that check the answer.

- `NEED-ODD-001` (`needEngagementPermittedInsideDeclaredEnvelope`): permit
  highway assistance engagement upon a driver request when each declared
  corridor, operating and observation-validity condition holds. Vehicle
  occupants and road users. Reviewed by `SC-ODD-007` on `SC-ODD-001`.
- `NEED-ODD-002` (`needEngagementWithheldOutsideDeclaredEnvelope`): withhold
  highway assistance engagement upon a driver request when a declared highway
  corridor or operating condition lies outside the envelope. Vehicle occupants
  and road users. Reviewed by `SC-ODD-008` on `SC-ODD-002`.
- `NEED-ODD-003` (`needBoundedExitOnOperatingEnvelopeDeparture`): initiate a
  bounded exit transition of active highway assistance when a declared highway
  corridor or operating condition leaves the envelope. Vehicle occupants and
  road users. Reviewed by `SC-ODD-009` on `SC-ODD-003` and `SC-ODD-004`.
- `NEED-ODD-004` (`needEngagementWithheldOnUnobservedConditions`): withhold
  highway assistance engagement upon a driver request when a required
  operating-condition or perception-health observation is stale or
  unavailable. Vehicle occupants and road users. Reviewed by `SC-ODD-010` on
  `SC-ODD-005`.
- `NEED-ODD-005` (`needBoundedFailClosedExitOnUnobservedConditions`): initiate
  a bounded fail-closed exit of active highway assistance when a required
  operating-condition or perception-health observation becomes stale or
  unavailable. Vehicle occupants and road users. Reviewed by `SC-ODD-011` on
  `SC-ODD-005`.
- `NEED-ODD-006` (`needOccupantNotificationOfEnvelopeStateAndCause`): publish
  declared envelope availability, engagement inhibition cause and runtime exit
  cause distinctly from collision warnings. Vehicle occupants. Reviewed by
  `SC-ODD-012` on `SC-ODD-001` to `SC-ODD-006`.
- `NEED-ODD-007` (`needStableEligibilityRecoveryAfterEnvelopeReturn`): restore
  assistance eligibility after exit or observation loss only after declared
  conditions hold continuously across a bounded recovery interval. Vehicle
  occupants and road users. Reviewed by `SC-ODD-013` on `SC-ODD-006`.
- `NEED-ODD-008` (`needExplicitDriverRequestForReEngagementAfterExit`):
  require a new driver activation request before permitting highway assistance
  re-engagement after an envelope departure or observation loss. Vehicle
  occupants and road users. Reviewed by `SC-ODD-014` on `SC-ODD-006`.
- `NEED-ODD-009` (`needIndependentEmergencyBrakingUnaltered`): leave
  independent emergency braking unaltered across highway operation. Vehicle
  occupants and road users. Reviewed by `SC-ODD-015` on `SC-ODD-001` to
  `SC-ODD-006`.
- `NEED-ODD-010` (`needMonitorIdentifiesProjectedODDAndConfigurationPerRun`):
  identify on each run the active projected ODD specification, monitor ruleset
  configuration and revision. Product-line engineers and verification
  engineers. Reviewed by `SC-ODD-016` on `SC-ODD-001` to `SC-ODD-006`.

Five Phase 1 concerns stay reviewer questions rather than separate needs.
`oddOperationalStateConcern` and `oddMonitorRealizationStructureConcern` attach
to `NEED-ODD-001` (`SC-ODD-007`). `oddScoreMonitorAndNotificationPathConcern`
attaches to `NEED-ODD-003` (`SC-ODD-009`) and `NEED-ODD-009` (`SC-ODD-015`).
`oddFailClosedMonitorStateConcern` attaches to `NEED-ODD-004` (`SC-ODD-010`),
`NEED-ODD-005` (`SC-ODD-011`) and `NEED-ODD-007` (`SC-ODD-013`).
`oddBoundaryObservationExchangeConcern` attaches to `NEED-ODD-006`
(`SC-ODD-012`).

No need states numeric thresholds, deadlines or realization components. Phase 5
derives verifiable requirements, numeric ODD bounds, timing limits and
fail-closed criteria, and Phases 6 to 8 select the architecture. Two Phase 4
table views publish this slice: `oddMonitoringNeedsView` and
`oddMonitoringNeedValidationView` (both framing `oddMonitoringNeedsConcern`).
No hardware sensor, on-road, safety, SOTIF, compliance or product-line
admission claim is made.

## Requirements (Phase 5)

The [requirements](../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_needs_requirements.sysml)
state what the runtime ODD monitor shall do and how each obligation is
verified. Each requirement takes the runtime ODD monitor as its subject and
derives from one Phase 4 need via `DerivesFromNeed`. Each carries one
verification method and explicit success criteria. Phase 5 initialized each
requirement at `VVStatus::NotStarted`, and Phase 10b closed all thirteen to
`VVStatus::Completed`. An owner decision of 2026-12-01 raised the proposal cap
from ten to thirteen requirements so every obligation stays singular with clean
Rule 5 isolation.

Phase 5 sets candidate highway ODD scenery bounds (`motorway` or
`dividedHighway`, `clear` lane markings, authorized or approaching zone).
Environmental and speed bounds require `none` or `lightRain`, visibility at
least `150 m`, `daylight` and ego speed at most `113 km/h`. It selects
controlled disengagement with driver handover notification over Eclipse S-CORE
for `gapODDFallbackMechanismOpen`. Every timing limit counts in simulation time
at the `100 ms` bench tick cadence:

- `REQ-ODD-001` (`inspect`, design constraint, from `NEED-ODD-001`): load
  operational bounds exclusively from the deterministic SysML-projected ODD
  ruleset.
- `REQ-ODD-002` (`test`, functional, from `NEED-ODD-001`): classify each COD
  sample into one fail-closed monitor state within `100 ms` of simulation time.
- `REQ-ODD-003` (`test`, functional, from `NEED-ODD-001`): output an engagement
  permit gate within `200 ms` of simulation time when `inODD` or
  `boundaryWarning` after startup recovery.
- `REQ-ODD-004` (`test`, functional, from `NEED-ODD-002`): output an engagement
  inhibition gate within `200 ms` of simulation time when `outOfODD`.
- `REQ-ODD-005` (`test`, functional, from `NEED-ODD-003`): issue the controlled
  disengagement trigger within `300 ms` of simulation time on active ODD
  departure.
- `REQ-ODD-006` (`test`, functional, from `NEED-ODD-004`): output an engagement
  inhibition gate within `200 ms` of simulation time when `unknownFailClosed`,
  including startup warm-up.
- `REQ-ODD-007` (`test`, functional, from `NEED-ODD-005`): trigger controlled
  disengagement within `200 ms` after an invalid sample, or in
  `(200 ms, 400 ms]` during silence.
- `REQ-ODD-008` (`test`, functional, from `NEED-ODD-006`): emit a separate
  monitor status publication identifying state and cause within `200 ms` of
  simulation time.
- `REQ-ODD-009` (`test`, design constraint, from `NEED-ODD-003` and
  `NEED-ODD-006`): carry gates, disengagement triggers and status publications
  over Eclipse S-CORE toward the candidate and AAOS SDV guest. Under Rule 5,
  only `REQ-ODD-009` carries platform variant links in Phase 9.
- `REQ-ODD-010` (`test`, functional, from `NEED-ODD-007`): restore `inODD` or
  `boundaryWarning` eligibility after continuous fresh valid in-ODD
  observations for `3.0 s` to `3.5 s` of simulation time.
- `REQ-ODD-011` (`test`, functional, from `NEED-ODD-008`): maintain engagement
  inhibition after controlled disengagement until a new driver activation
  request arrives after eligibility restoration.
- `REQ-ODD-012` (`analyze`, design constraint, from `NEED-ODD-009`): issue zero
  commands, gates or state overrides to the independent emergency braking path
  across every monitor state.
- `REQ-ODD-013` (`test`, functional, from `NEED-ODD-010`): record monitor run
  identity (artifact SHA-256 digests, commit, diff and verbatim settings)
  before the first COD sample.

The `oddMonitoringRequirementsView` table shows the verification method and
success criteria for each requirement. Its `SystemRequirementDefinitionViewpoint`
frames `oddMonitoringRequirementTraceConcern` and
`oddVerdictAndProjectionAssuranceConcern`. Use the table to check what a
verdict requires. Use `oddMonitoringAssuranceView` in Verification to check
the evidence and its limits.

Phase 5 left empirical feasibility of
every candidate threshold to the `Town06_Opt` readiness probe, later confirmed
in probe P1 and Phase 10b. No hardware sensor, on-road, safety, SOTIF,
compliance or product-line admission claim is made.

## Functional architecture (Phase 6)

The [functional architecture](../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_functional_architecture.sysml)
(`DE4SDV_ODDMonitoringFunctionalArchitecture`) decomposes the runtime ODD
monitor into seven plain SysML v2 functions inside
`ODDMonitoringFunctionalFlow`. Eleven Phase 5 requirements allocate across
eighteen untyped `allocation` usages covering every function and all ten
functional requirements. Two platform and structural design constraints defer
to Phase 8 by dependency (`REQ-ODD-009` and `REQ-ODD-012`).

- `oddLoadProjectedODDRuleset` (`REQ-ODD-001`): loads highway operational
  bounds exclusively from the deterministic SysML-projected ODD ruleset with
  zero hard-coded overrides.
- `oddRecordMonitorRunIdentity` (`REQ-ODD-013`): records the monitor run
  identity before the monitor supervises the first COD sample.
- `oddSuperviseCODObservations` (`REQ-ODD-002`, `REQ-ODD-005`, `REQ-ODD-007`):
  receives onboard and external world observations separately, assembles the
  COD sample and supervises validity and `200 ms` freshness.
- `oddEvaluateCODCompliance` (`REQ-ODD-002`, `REQ-ODD-005`, `REQ-ODD-007`,
  `REQ-ODD-010`): classifies each COD sample within `100 ms` and enforces
  `3.0 s` to `3.5 s` continuous recovery hysteresis.
- `oddTriggerControlledDisengagement` (`REQ-ODD-005`, `REQ-ODD-007`): computes
  the exit-condition trigger order on ODD departure or observation loss and
  asserts zero triggers inside the ODD.
- `oddGateHighwayEngagement` (`REQ-ODD-003`, `REQ-ODD-004`, `REQ-ODD-005`,
  `REQ-ODD-006`, `REQ-ODD-007`, `REQ-ODD-011`): tracks active assistance and
  drives the single gate output. Holds the post-disengagement latch until a
  fresh driver request arrives after recovery.
- `oddPublishMonitorStatus` (`REQ-ODD-008`): emits monitor state and cause
  within `200 ms` on a channel separate from collision warnings and feeds no
  upstream control function.

`ODDMonitoringSystemProcess` runs `oddMonitoringFunctionalFlow` between seven
Phase 2 context parts bound by reference with eight boundary flows and zero
flow to `protectedAEBSPath`. `ODDMonitorComplianceStates` defines the four
fail-closed monitor states (`oddUnknownFailClosed`, `oddInODD`,
`oddBoundaryWarning`, `oddOutOfODD`) and twelve transitions.
`ODDComplianceMonitorFunctionalBoundary` declares five conceptual ISQ ports
reusing `DE4SDV_OperationalDomain` types with zero vehicle signal specification
typing.

Five Phase 6 views publish this slice: `oddMonitoringFunctionBreakdownView`,
`oddMonitoringRequirementFunctionMatrixView`, `oddMonitoringSystemProcessView`
(answering `oddBoundaryObservationExchangeConcern`),
`oddMonitoringStateTableView` (answering `oddFailClosedMonitorStateConcern`)
and `oddMonitoringFunctionalInterfaceView`. On 2026-12-05, the owner chose to
build technology-independent Phase 6 first and place the `Town06_Opt` readiness
probe before Phase 8 physical realization. No logical element, software
process, signal typing, hardware sensor, on-road, safety, SOTIF, compliance or
product-line admission claim is made.

## Logical architecture (Phase 7)

Phase 7 gives the runtime ODD monitor five logical elements in
`DE4SDV_ODDMonitoringLogicalArchitecture`. `ODDComplianceMonitorLogicalSystem`
specializes `ODDComplianceMonitorFunctionalBoundary` under the
`LogicalArchitecture` anchor, so it keeps the five boundary ports.
`ODDMonitoringResponsibility` assigns each of the seven functions to its
logical element. The standalone monitor and the vehicle use these assignments.
On 2026-12-05, the owner chose five logical elements for seven functions.
Functions share a logical element when nothing asks for separate placement.
They split where a requirement constrains an exchange, an observability
boundary isolates observation sources or publication stays one-way.

- `oddRulesetAuthority` carries `oddLoadProjectedODDRuleset` and
  `oddRecordMonitorRunIdentity` (`REQ-ODD-001`, `REQ-ODD-013`). Both functions
  share startup custody before the first COD sample with zero downstream
  runtime input, so they share one logical element.
- `oddObservationSupervisor` carries `oddSuperviseCODObservations`
  (`REQ-ODD-002`, `REQ-ODD-005`, `REQ-ODD-007`). It keeps onboard vehicle
  observations and external world observations on separate inputs
  (`gapODDObservabilityOracleVsOnboard`) and enforces `200 ms` freshness before
  compliance logic, so it stands alone.
- `oddComplianceEvaluator` carries `oddEvaluateCODCompliance` (`REQ-ODD-002`,
  `REQ-ODD-005`, `REQ-ODD-007`, `REQ-ODD-010`). It owns `100 ms` fail-closed
  state classification and `3.0 s` to `3.5 s` continuous recovery hysteresis.
  It stands alone as the single compliance state authority.
- `oddEngagementGate` carries `oddTriggerControlledDisengagement` and
  `oddGateHighwayEngagement` (`REQ-ODD-003` to `REQ-ODD-007`, `REQ-ODD-011`).
  Exit triggering and engagement gating share active-assistance state, the
  post-disengagement latch and the single gate output, so both share one
  logical element.
- `oddStatusPublisher` carries `oddPublishMonitorStatus` (`REQ-ODD-008`). It
  publishes state and active cause within `200 ms` on a separate channel and
  feeds zero upstream element (`gapODDHmiPresentationBoundaryOpen`), so it
  stands alone.

Five boundary delegations link the inherited ports to the elements that take or
provide their items. They keep onboard and external observations on separate
inputs and leave zero port to the independent emergency braking path. Inside,
projected ruleset bounds run from `oddRulesetAuthority` to
`oddObservationSupervisor` and `oddComplianceEvaluator`. Supervised COD samples
run from `oddObservationSupervisor` to `oddComplianceEvaluator`. Compliance
assessments run from `oddComplianceEvaluator` to `oddEngagementGate` and
`oddStatusPublisher`, and gate decision events run from `oddEngagementGate` to
`oddStatusPublisher`. Zero connections feed back from `oddEngagementGate` or
`oddStatusPublisher` to upstream elements. `REQ-ODD-009` constrains the
platform path carrying monitor outputs, and `REQ-ODD-012` forbids commands,
gates or overrides to the independent emergency braking path. Phase 8 carries
both design constraints by the elements that it places on those paths.

Three views publish Phase 7: the logical structure tree
(`oddMonitoringLogicalStructureView`), the function-to-logical-element mapping
matrix (`oddMonitoringFunctionMappingView`) and the internal exchange
interconnection diagram (`oddMonitoringInternalExchangeView`).
`tests/test_odd_monitoring_logical_architecture.py` pins the five elements,
eleven connections, acyclic one-way flow, seven nested allocations, the monitor
assignment, three views, package skeleton and guide parity.

## Physical and software realization (Phase 8)

Phase 8 places the five Phase 7 logical elements onto System 1 software in
`DE4SDV_ODDMonitoringPhysicalSoftwareRealization`.
`ODDComplianceMonitorSoftwareRealization` specializes
`ODDComplianceMonitorSystem` under the `PhysicalSoftwareRealization` anchor
(ADR 0028) and keeps the Phase 0 boundary intact. `ODDMonitoringCentralComputer`
hosts the monitor on the main side beside reused Eclipse S-CORE services and
references generic `OSPlatformLayer` and `HypervisorLayer` layers for Phase 9
binding. Two AAOS SDV guests (`ODDMonitoringSDVCoreGuest` and
`ODDMonitoringIVIGuest`) carry one-way ODD status notifications to
`ODDStatusPresentationApplication`. No System 2 simulator host or bench guest
host appears as a System 1 part, and this increment declares no E/E topology.

Five plain SysML v2 software elements realize the five logical elements
one-to-one across two Eclipse S-CORE C++ programs:

- `ODDRulesetAndIdentityService` (standalone startup service started first by
  Launch Manager) carries `oddRulesetAuthority`. A System 2 exporter reads the
  pinned SysML v2 API or serialized model export (ADR 0011) at build or run
  time. It generates one ASAM OpenODD 1.0.0 JSON file
  (`highway_corridor.openodd.json`), never committed to git, with zero
  redundant YAML copy. `ODDRulesetAndIdentityService` loads highway ODD bounds
  offline exclusively from that JSON file. It writes `odd_run_identity.json`
  with the SHA-256 digest, build commit, source diff and launch settings. Then
  it publishes active bounds on `mw::com` `7420` at `1 Hz` for late
  subscribers.
- `ODDObservationIngressModule` (inside `ODDComplianceMonitorSCOREApplication`)
  carries `oddObservationSupervisor`. It subscribes to onboard vehicle
  observations on `mw::com` `7421`, typing `egoSpeed` at the port by COVESA VSS
  `Vehicle_Speed`. External world and map-zone telemetry stays separate on
  `mw::com` `7422` (non-VSS).
- `ODDComplianceEngineModule` carries `oddComplianceEvaluator`. It starts in
  `unknownFailClosed`, classifies supervised samples within `100 ms` of
  simulation time and enforces `3.0 s` to `3.5 s` continuous recovery
  hysteresis.
- `ODDEngagementGateModule` carries `oddEngagementGate`. It receives activation
  requests on `mw::com` `7425`, tracks active assistance and holds the manual
  re-engagement latch. It publishes permit, inhibit and controlled
  disengagement gates on `mw::com` `7423` toward the `INC-DRIVING-002`
  candidate (`REQ-ODD-009`). Zero port or command touches the independent
  emergency braking path (`REQ-ODD-012`).
- `ODDStatusPublisherModule` carries `oddStatusPublisher`. It publishes state
  and active cause strictly one-way on `mw::com` `7424` through `gatewayd` and
  `someipd` (`REQ-ODD-009`). SOME/IP `0x4df4` (TCP `30514`) and AAOS SDV Core
  Data Tunnel (`de4sdv.odd.v1.MonitorStatusNotification`,
  `de4sdv-odd-monitor-status`) carry notifications through IVI SDV Gateway to
  `ODDStatusPresentationApplication`. That path stays separate from collision
  warning `0x4df1` (TCP `30511`) and HMI services `0x4df2` and `0x4df3`.

Seven complete `SystemToSoftwareSignalMappingCandidate` records cover every
crossing logical element (`MAP-ODD-RULESET-BOUNDS` through
`MAP-ODD-STATUS-NOTIFICATION`). Native dependencies from the realizing
elements carry `REQ-ODD-009` and `REQ-ODD-012`. Comments on the Phase 0 gaps
and assumptions record `Town06_Opt` readiness probe P1 (`2026-12-05`, run
`odd-p1-20261205T224415Z`, CARLA 1.0 commit `14ac3b1a50`) as simulated
feasibility data only. Those records document Unreal Engine 5.8 fog and night
visual bounds and server-side camera isolation of `GAP-DRIVING-014`. Phase 8
recorded two realization gaps carried into Phase 10: `GAP-ODD-001` covers the
candidate `mw::com` `7423` gate consumer seam. `GAP-ODD-002` covers the AAOS
SDV `0x4df4` broker catalog, Data Tunnel topic and IVI presentation app. Phase
10b kept residual bounds of both gaps in `GAP-ODD-003`.

Three canonical views publish Phase 8: the physical structure tree
(`oddMonitoringPhysicalStructureView`, answering
`oddMonitorRealizationStructureConcern`) and the logical-to-software mapping
matrix (`oddMonitoringPhysicalLogicalMappingView`). The physical internal
exchange diagram (`oddMonitoringPhysicalInternalExchangeView`) answers
`oddScoreMonitorAndNotificationPathConcern`.
`tests/test_odd_monitoring_physical_software_realization.py` pins the System 1
boundary, five allocations, seven signal mappings, channel separation, AEBS
isolation, three views, prose clarity and guide parity.

## Variability and configuration (Phase 9)

[`odd_monitoring_variability_configuration.sysml`](../../textual-notation-of-model/packages/features/odd/odd_monitoring_variability_configuration.sysml)
places `ODDMonitoringPhysicalSystem` into one configured product
(`ODD-CONFIG-001`) under `DE4SDV_ODDMonitoringVariabilityConfiguration`.
Phase 3 recorded no feature-model delta, so Phase 9 adds no feature,
constraint, shared asset, configuration, receipt or projection.

- **Reused configuration.** `ODD-CONFIG-001` reuses the existing VisionPilot
  S-CORE reference configuration (`driverAssistanceVisionPilotSCOREReference`)
  and its generated projection (`DriverAssistanceVisionPilotSCOREReference`).
  That configuration selects VisionPilot, Eclipse S-CORE, Linux and KVM on the
  main side, plus Android and AAOS SDV middleware on the guest side. It also
  selects camera sensing, the HMI display, adaptive cruise control and
  lane-keep assist. This increment claims nothing of adaptive cruise control or
  lane-keep assist. The committed receipt (`sdv_product_line.receipt.json`)
  records the configuration as **valid, and the governed scope does not admit
  it**. Changes to shared inputs can require fresh receipts without a change
  to any selection. Retained verdicts keep their original receipt digest.
- **Configured product assembly.**
  `ODDMonitoringVisionPilotSCOREConfiguredProduct` specializes
  `ProductLineConfiguredProduct` and no member-product type. It composes
  `oddPlatformStack` (`DriverAssistanceVisionPilotSCOREReference`) beside
  `oddMonitoringRealization` (`ODDMonitoringPhysicalSystem`). Two bindings
  (`oddCentralComputerOSBoundToSelectedOperatingSystem` and
  `oddCentralComputerHypervisorBoundToSelectedHypervisor`) equate the central
  computer's referenced `os` and `hypervisor` to Linux and KVM. Main-side
  `scoreServices` (`EclipseSCORE`) and guest VM layers (`AndroidHLOS`,
  `AndroidSDVMiddleware`) remain owned beside `oddPlatformStack` and stay
  type-guarded. `ODD-CONFIG-001` binds the exact receipt SHA-256 and traces
  `GAP-ODD-001`, `GAP-ODD-002` and `gapODDProductLineAdmissionOpen`.
- **Feature dependencies.** In the monitor package,
  `oddComplianceMonitorSystemOnVisionPilotFeature` links
  `oddComplianceMonitorSystem` to `visionPilot`. This trace does not select
  a monitor in a derived product. In the needs and requirements package,
  `reqExchangeODDMonitorOutputsOverEclipseSCOREOnEclipseSCORE` and
  `reqExchangeODDMonitorOutputsOverEclipseSCOREOnGuestAndroidSDV` link only
  `REQ-ODD-009` to `eclipseSCORE` and `guestAndroidSDV`. The remaining twelve
  requirements carry zero feature links of their own.
- **Views and checks.** Two tree views publish Phase 9:
  `oddProductLineConfigurationView` (seven projected layer selections) and
  `oddProductModelAssemblyView` (definition, parts, bindings and the
  `configuredProduct` usage `ODD-CONFIG-001`).
  `tests/test_odd_monitoring_variability_configuration.py` pins configuration
  reuse, receipt integrity, layer bindings, Rule 5 links, views, naming
  registration, prose clarity and guide parity.

## Verification and evidence (Phase 10, slices 10a and 10b)

[`odd_monitoring_verification_evidence.sysml`](../../textual-notation-of-model/packages/shared-assets/verification/odd_monitoring_verification_evidence.sysml)
adds `DE4SDV_ODDMonitoringVerificationEvidence` with thirteen verification
cases (`VC-ODD-001` to `VC-ODD-013`), twenty-two retained evidence records
(`EVID-ODD-001` to `EVID-ODD-022`), assurance structure and two Phase 10 review
views. Judged closed-loop campaign `odd-live-20261206` executed on `Town06_Opt`
at merged commit `7ecb7ac8` (tested feature commit `595eb71e`, identical tree
`e5735996`). All thirteen cases yield `Pass (bounded)`
(`passBoundedVerification`, `13 pass`, `0 fail`, `0 inconclusive`, `0 error`),
and all thirteen requirements carry `VVStatus::Completed`. Stakeholder need
validation stays planned in Phase 4 (`SC-ODD-007` to `SC-ODD-016`), and Phase
10 adds no validation case.

- **Subject binding and methods.** `ODDMonitoringVerificationBench` references
  `ODD-CONFIG-001` and binds `oddVerifiedMonitor` to `oddMonitorSoftware`.
  Thirteen verification cases map one-to-one to `REQ-ODD-001` through
  `REQ-ODD-013` with zero `satisfy` statements. `VC-ODD-001` (`REQ-ODD-001`)
  inspects the Phase 8 realization, full monitor software (`EVID-ODD-022`), and
  every judged run's `odd_run_identity.json` (`EVID-ODD-001` to
  `EVID-ODD-021`). `VC-ODD-012` (`REQ-ODD-012`) analyzes both static code and
  bus traces across `SC-ODD-001` to `SC-ODD-006`. Eleven `test` cases
  (`VC-ODD-002` to `VC-ODD-011` and `VC-ODD-013`) evaluate all twenty-one
  judged closed-loop runs on `Town06_Opt`. `VC-ODD-009` (`REQ-ODD-009`) reads
  both realization inspection and bus traces.
- **Outcome map and retained records.** `ODDMonitoringScenarioIdentity` names
  `SC-ODD-001` to `SC-ODD-006`, and `ODDMonitoringEvidenceOutcome` maps six
  outcomes onto `VerdictKind` via `MapODDMonitoringEvidenceOutcomeToVerdict`.
  Two schemas define the retained records: `RetainedODDMonitoringRunEvidence`
  (`EVID-ODD-001` to `EVID-ODD-021`) and
  `RetainedODDMonitoringRealizationInspection` (`EVID-ODD-022`), both binding
  `ODD-CONFIG-001` and its receipt SHA-256. Missing, partial or unjudged
  records yield `inconclusiveMissingEvidence`, never pass. An adversarial
  missing-run check confirmed `13/13` `inconclusiveMissingEvidence`.
- **System 2 bench runtime model and ADR 0011 projection (slice 10b-1).**
  `oddMonitoringBenchRuntimeTopology` specifies the machine-readable highway
  ODD ruleset bounds (`projectedRulesetSpec`), four Eclipse S-CORE process
  bindings (`3620` to `3623`), and six `mw::com` contracts (`7420` to `7425`).
  It binds SOME/IP `0x4df4` (TCP `30514`), Data Tunnel topic
  `de4sdv.odd.v1.MonitorStatusNotification` (`de4sdv-odd-monitor-status`), and
  `Town06_Opt` geometry plus five weather presets. It forbids monitor writes to
  `7310`, `7404`, `7411`, `7412`, `7413`, and `0x4df1`. It also specifies the
  twenty-one-run judged schedule across `SC-ODD-001` to `SC-ODD-006` and eleven
  `REQ-ODD-013` configuration roles. System 1 software elements and AAOS SDV
  guests bind via `ReferenceSubsetting`. ADR 0011 projection emitted
  `highway_corridor.openodd.json` (`acc96cee...`) and eleven ephemeral runtime
  configs on demand with zero committed YAML or JSON copies. Clean checkout at
  commit `7ecb7ac8` reproduced that digest and all eleven runtime configs with
  zero mismatches.
- **Live campaign results and residual bounds (`GAP-ODD-003`).**
  `oddMonitoringVerificationSystem` executed all thirteen cases in campaign
  `odd-live-20261206` over CARLA `1.0-14ac3b1a5` (`Town06_Opt`), native C++20
  Eclipse S-CORE `0.6.0` binaries, and `Enforcing` AAOS SDV guests
  (`CP2A.260605.016`). Across all twenty-one runs, `1,372/1,372` COD samples
  matched the reference oracle with `10.179 ms` worst evaluation latency
  (`<= 100 ms`), `0` collisions, and `0.0` weather error. `60/60` status frames
  traversed `mw::com 7424` and `0x4df4` (`21/21` accepted `sdv_core_cf` TCP
  subscriptions, `0` rejections), with `0` static or runtime AEBS writes.
  `GAP-ODD-003` (`gapODDVerificationEnvironmentOpen`) records the residual
  bench limits. The baseline accepts external CARLA telemetry on
  `mw::com 7422` (`gapODDObservabilityOracleVsOnboard`). The standalone
  `odd_candidate_gate_consumer` leaves VisionPilot internal wiring deferred
  (`GAP-ODD-001`). The compiled IVI APK (`e6dbfa53...`) stayed uninstalled on
  `sdv_ivi_cf` (`GAP-ODD-002`), and `sdv_someip_broker_agent` logs no
  per-frame INFO lines.
- **Committed evidence bundle.** Small machine-readable records sit in
  [`implementation/odd-monitoring-bench/evidence/odd-live-20261206/`](../../implementation/odd-monitoring-bench/evidence/odd-live-20261206/README.md)
  (`verdicts.json`, `session_summary.json`, `inspection_and_reproduction.json`
  and `570` `SHA256SUMS` digests).
- **Assurance structure and review views.** Seven claims and seven supporting
  arguments cover all seven non-boundary Phase 1 concerns and all thirteen
  cases, bounded to `ODD-CONFIG-001` on simulated `Town06_Opt`. Fourteen
  counter-claims trace to technical limits, assumptions, concerns and gaps.
  `oddMonitoringAssuranceView` frames
  `oddVerdictAndProjectionAssuranceConcern` with all twenty-two retained
  evidence records, and `oddMonitoringVerificationCasesView` frames
  `oddMonitoringVerificationCasesConcern` with all seven canonical columns.
  `tests/test_odd_monitoring_verification_evidence.py` and
  `tests/test_odd_monitoring_live_evidence.py` pin the enums, schemas,
  bench binding, all thirteen cases and twenty-two retained records. They also
  pin the System 2 topology, assurance links, both views, evidence bundle,
  lexical hygiene, prose clarity and guide parity.

## Baseline (Phase 11)

The pre-consolidation `odd_monitoring_framing.sysml` records
`oddMonitoringBaselineDecision` (`BL-ODD-001-P11`). The original 10 gap records
carry the dispositions below. The monitor keeps the input limitation and
admission gap. The realization and bench keep their three deferred gaps.
The five withdrawn gaps belong only to the historical record.

- **Accepted: the increment model, bench and bounded ODD evidence.** The
  baseline accepts the SysML model of phases 0 to 10 (`ODD-CONFIG-001`), the
  pure-SysML-projected bench at merged commit `7ecb7ac8`, and retained campaign
  `odd-live-20261206`. Campaign `odd-live-20261206` holds `EVID-ODD-001` to
  `EVID-ODD-022`, `21/21` judged runs, and `13/13` `pass` verdicts under
  unmodified evaluators and independent audit. By the owner decision of
  2026-12-06, the baseline establishes DE4SDV's SysML v2 ODD model, OpenODD
  projection, and Eclipse S-CORE runtime ODD monitor as a candidate. It does
  not admit `ODD-CONFIG-001` or runtime ODD monitoring to governed
  product-line scope under ADR 0014. Product-line admission waits for
  multi-member ODD variability, VisionPilot internal gate wiring
  (`GAP-ODD-001`), and IVI APK installation (`GAP-ODD-002`). It also waits for
  ML OOD or OMS monitoring, lateral Minimal Risk Maneuver control, and physical
  sensor calibration. Stakeholder validation (`SC-ODD-007` to `SC-ODD-016`) and
  ADR 0014 scope change control wait as well.
- **Known limits: accepted, open in this baseline.**
  `gapODDObservabilityOracleVsOnboard`: external CARLA world and map-zone
  telemetry on `mw::com 7422` stands in for onboard weather and visibility
  perception. System 1 keeps onboard speed and perception inputs separate on
  `mw::com 7421` without claiming onboard meteorological sensing.
- **Deferred to a later increment.** `gapODDProductLineAdmissionOpen` defers
  multi-member ODD variability, ML OOD or OMS monitoring, lateral MRM control,
  sensor calibration, and ADR 0014 scope admission.
  `gapODDCandidateGateConsumerUnbuilt` (`GAP-ODD-001`) defers wiring the
  `mw::com 7423` gate consumer inside VisionPilot's `score_interface` beyond
  standalone `odd_candidate_gate_consumer`.
  `gapODDStatusGuestBrokerAndAppUnbuilt` (`GAP-ODD-002`) defers installing and
  running the compiled `ODDStatusPresentationApplication` APK on `sdv_ivi_cf`.
  `gapODDVerificationEnvironmentOpen` (`GAP-ODD-003`) defers residual System 2
  bench limits, `sdv_someip_broker_agent` reflection-log visibility, and
  planned Phase 4 stakeholder validation (`SC-ODD-007` to `SC-ODD-016`).
- **Withdrawn at the baseline decision.** Five framing gaps no longer hold
  after Phases 5 to 10. The snapshot preserves their original identities:
  `gapODDNumericBoundsAndDeadlinesOpen`,
  `gapODDFallbackMechanismOpen`, `gapODDOpenODDProjectionContractOpen`,
  `gapODDCameraPathLossCarryover`, and `gapODDHmiPresentationBoundaryOpen`.

| Case | Verdict | Bounded evidence (`odd-live-20261206` at `7ecb7ac8`) |
| --- | --- | --- |
| VC-ODD-001 | pass | `10` C++20 files: `0` overrides, `0` parallel copies; `21/21` OpenODD SHA-256 `acc96cee...` (`EVID-ODD-022`, `EVID-ODD-001`..`021`). |
| VC-ODD-002 | pass | `1,372/1,372` COD samples matched oracle 1:1; worst evaluation latency `10.179 ms <= 100 ms` (`EVID-ODD-001`..`021`). |
| VC-ODD-003 | pass | Both `SC-ODD-001` nominal runs permitted activation in `inODD` and `boundaryWarning` `<= 200 ms`, `0` inhibits (`EVID-ODD-001`..`002`). |
| VC-ODD-004 | pass | All `7/7` `SC-ODD-002` single-attribute out-of-ODD runs inhibited `<= 200 ms`, `0` permits (`EVID-ODD-003`..`009`). |
| VC-ODD-005 | pass | All `5/5` `SC-ODD-003` and `SC-ODD-004` active departures issued `controlledDisengage` `<= 300 ms`, `0` spurious (`EVID-ODD-010`..`014`). |
| VC-ODD-006 | pass | All `3/3` pre-activation `SC-ODD-005` `unknownFailClosed` runs inhibited with exact cause `<= 200 ms`, `0` permits (`EVID-ODD-015`..`017`). |
| VC-ODD-007 | pass | Active invalid sample disengaged `<= 200 ms`; active silence disengaged at `+300 ms` in `(200, 400] ms`, `0` early (`EVID-ODD-018`..`019`). |
| VC-ODD-008 | pass | `60/60` state transitions and inhibitions published exact state and cause on `7424`/`0x4df4` `<= 200 ms`, separate from `0x4df1` (`EVID-ODD-001`..`021`). |
| VC-ODD-009 | pass | All `6` `mw::com` services (`7420`..`7425`), standalone consumer (`0/21` mismatches), and `21/21` `sdv_core_cf` `0x4df4` subscriptions (`EVID-ODD-022`, `001`..`021`). |
| VC-ODD-010 | pass | `12/12` startup warm-ups and `2/2` `SC-ODD-006` recoveries held fail-closed `< 3.0 s`, reset on interruption, restored in `[3.0, 3.5] s` (`EVID-ODD-001`..`021`). |
| VC-ODD-011 | pass | Post-disengagement latch emitted `0` auto-permits, inhibited `1` premature request, permitted manual re-engage `<= 200 ms` (`EVID-ODD-020`..`021`). |
| VC-ODD-012 | pass | Static inspection and runtime bus traces confirmed `0` static interfaces and `0` runtime writes to AEBS (`EVID-ODD-022`, `001`..`021`). |
| VC-ODD-013 | pass | `21/21` runs wrote `odd_run_identity.json` pre-COD; clean `7ecb7ac8` re-projection reproduced `acc96cee...` and `11/11` configs (`0` mismatches). |

No onboard meteorological perception, hardware sensor, on-road, operational
validation, safety, SOTIF, freedom-from-interference, compliance,
type-approval, certification, homologation, or product-line admission claim
follows from this baseline. Every verdict holds for the executed `Town06_Opt`
configuration only (`asmODDSimulatedWorldStandsIn`).

`tests/test_odd_monitoring_baseline.py` pins `oddMonitoringBaselineDecision`,
all 10 original dispositions, the archived view, the five live limits,
prose clarity, and this section.

## What the framing already records as open

These were the initial questions, in the words of the original model.
Use the baseline above for their dispositions, not this historical list.

- **Formal numeric ODD bounds and timing deadlines**
  (`gapODDNumericBoundsAndDeadlinesOpen`). gapDeclaredOperatingConditions of
  INC-DRIVING-002 states prose limits for VisionPilot. Those limits cover
  highways, clear lane markings, fair weather, visibility, speed up to 70 mph
  (113 km/h) and no roadwork. It sets no formal predicates, exit-detection
  deadlines, freshness limits or recovery hysteresis rules. Phase 5 derives
  concrete numeric thresholds, deadlines and fail-closed criteria with explicit
  simulation-time bindings.
- **Simulated world oracle versus onboard perception observability**
  (`gapODDObservabilityOracleVsOnboard`). In simulation, precipitation,
  visibility range, illumination, roadway class and zone status can come from a
  world or map-zone feed instead of onboard camera estimation. How System 1
  separates onboard observable inputs from System 2 world-state injection is
  open for Phases 2, 6 to 8 and the readiness probe. How bench-injected
  environmental feeds stay bounded against overclaiming onboard weather
  perception stays open there too.
- **Bounded System 1 fallback response** (`gapODDFallbackMechanismOpen`). Which
  bounded System 1 fallback response governs an outOfODD or unknownFailClosed
  transition is open for Phases 5 to 8. Candidate options are engagement
  inhibition, bounded longitudinal deceleration over Eclipse S-CORE or
  controlled disengagement with handover request while keeping AEBS
  independent.
- **ASAM OpenODD 1.0.0 projection schema contract**
  (`gapODDOpenODDProjectionContractOpen`). Which ASAM OpenODD 1.0.0 schema
  subset DE4SDV projects from SysML v2 is open for Phases 6 to 8 and Phase 10.
  The YAML or JSON layout stays open there too. The projection keeps SysML v2
  as the single source of truth with no hand-edited mirror files.
- **Camera-path startup image loss carryover**
  (`gapODDCameraPathLossCarryover`). INC-DRIVING-002 baseline
  (BL-DRIVING-002-P11) left open camera-image loss during the first 5 s of a
  run on the S-CORE GPU host (GAP-DRIVING-014). How the ODD monitor
  distinguishes startup warm-up from runtime perception loss is open for Phase
  5 criteria, the readiness probe and Phase 10. That rule keeps Phase 10
  verdicts free of startup-induced inconclusive results.
- **AAOS SDV ODD presentation boundary** (`gapODDHmiPresentationBoundaryOpen`).
  How AAOS SDV presents ODD state, inhibition reason and exit cause is open for
  Phases 2 and 6 to 8. That presentation must not collide with the independent
  AEBS collision warning (gapDriverHmiInProductLine).
- **Product-line variability and scope admission boundary**
  (`gapODDProductLineAdmissionOpen`). Meeting simulation criteria for one
  camera-only configuration leaves multi-member ODD variability (such as
  camera-only versus LiDAR-plus-camera envelopes) outside this increment. ML
  OOD and OMS monitoring, lateral Minimal Risk Maneuver control, sensor
  calibration and ADR 0014 scope admission also stay outside. Any scope
  promotion waits for a separate owner decision.

## Boundaries

The runtime ODD monitor is a proposed **System 1** subject for a European
divided multi-lane highway corridor. That corridor has right-hand traffic, at
least two lanes per direction, clear lane markings, no junctions, no vulnerable
road users and a geofenced authorized zone. Five **System 1** parts sit outside
its boundary, and none is an enabler. Those parts are the `INC-DRIVING-002`
application, vehicle sensing, localization and actuation, the Eclipse S-CORE
path, the AAOS SDV guest and the protected AEBS path.

The CARLA closed-loop simulation bench on `Town06_Opt` is a **System 2**
enabler, not a vehicle feature. Projection scripts, scenario definitions and
weather or zone injectors are also **System 2** enablers. Cloud hosts, AAOS
SDV capture, recordings and fail-closed evaluators stay **System 2** enablers
as well.

Every measured latency, classification and exit verdict belongs to the
simulated environment and configuration only. No physical meteorological sensor,
real GNSS map-matching or on-road claim follows. No safety case, SOTIF
argument, compliance or product-line admission follows from this framing.

## Next obligation and execution limits

The increment ended at its baseline decision. On 2026-12-01, the owner started
`INC-ODD-001` and advanced Phases 0 to 5 through framing, concerns, operational
context, capability classification, stakeholder needs and requirements. On
2026-12-05, the owner advanced Phases 6 and 7, ran `Town06_Opt` readiness probe
P1 (`odd-p1-20261205T224415Z`) and advanced Phase 8. On 2026-12-06, the owner
decided Rule 5 scoping for `oddComplianceMonitorSystem` and advanced Phases 9
and 10a. On the same date, Phase 10b campaign `odd-live-20261206` ran at
commit `7ecb7ac8` (`EVID-ODD-001` to `EVID-ODD-022`, `13/13` pass,
`REQ-ODD-001` to `REQ-ODD-013` at `VVStatus::Completed`). On 2026-12-06, the
owner closed Phase 11 (`BL-ODD-001-P11`), establishing the highway ODD
monitoring pattern as a candidate without ADR 0014 product-line scope
admission. Phase 3 records no feature-model delta, and review judges it. Its
one blocking check has nothing to evaluate, so the Method Check lists Phase 3
as vacuous, with a prompt for review. Later increments take up multi-member ODD
variability, VisionPilot internal gate wiring (`GAP-ODD-001`), and IVI APK
installation (`GAP-ODD-002`). They also take up ML OOD or OMS monitoring,
lateral MRM control, sensor calibration, stakeholder validation (`SC-ODD-007`
to `SC-ODD-016`), and ADR 0014 scope change control.

Before any paid cloud readiness probe or campaign, follow three rules:

- Refresh the regional price, capacity and available credit.
- Obtain the owner's authorization.
- Verify bounded shutdown with evidence export first.

Starting this increment launches no compute and authorizes no spend.

## Check the framing change

1. Run `sysand sync`.
2. Run `python scripts/check_repo.py`.
3. Run `python scripts/smoke_test.py`.
4. Run `python scripts/check_prose_clarity.py --base origin/main --worktree`.
5. Run `python -m pytest tests/test_odd_monitoring_framing.py tests/test_odd_monitoring_operational_context.py tests/test_odd_monitoring_capability_classification.py tests/test_odd_monitoring_needs_requirements.py tests/test_odd_monitoring_functional_architecture.py tests/test_odd_monitoring_logical_architecture.py tests/test_odd_monitoring_physical_software_realization.py tests/test_odd_monitoring_variability_configuration.py tests/test_odd_monitoring_verification_evidence.py tests/test_odd_monitoring_live_evidence.py tests/test_odd_monitoring_baseline.py tests/test_verification_case_tables.py tests/test_views_per_phase.py tests/test_concern_docs_name_their_holders.py tests/test_trace_allocation_completeness.py -q`.

These are repository and lexical checks, not SysML semantic validation and not
runtime verification. If a licensed validator is available, run `python
scripts/validate_sysml.py`. Otherwise, request **Privileged Syside Validation**
on the reviewed head. Compare the published views with the diagrams from
that run. The original framing diagram stays in the tagged snapshot.
