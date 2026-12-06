/*
 * DE4SDV Operational Design Domain (ODD) monitoring: Phase 0 framing, the
 * Phase 1 concerns and the baseline decision of Phase 11. One increment spans
 * framing, realization, closed-loop verification of a restrictive SysML v2 ODD
 * specification and runtime ODD monitor, and the baseline decision. The
 * increment builds alongside the INC-DRIVING-002 camera-only driver-assistance
 * candidate and projects ASAM OpenODD 1.0.0 deterministically. The framing
 * asserts no implementation, no runtime result, no product-line admission and
 * no compliance.
 */
package DE4SDV_ODDMonitoringFraming {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_RequirementsKernel::*;
  private import DE4SDV_IncrementWorkflow::IncrementCharter;
  private import DE4SDV_MethodProcess::*;
  private import DE4SDV_MethodViewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_DriverAssistanceFraming::driverAssistanceBaselineDecision;
  private import DE4SDV_DriverAssistanceFraming::gapDeclaredOperatingConditions;
  private import SAF_Viewpoints::*;
  private import Views::*;

  occurrence def ODDMonitoringIncrement :> EngineeringIncrement;

  occurrence <'INC-ODD-001'> oddMonitoringIncrement : ODDMonitoringIncrement {
    doc /*
     * Owner-requested increment on ODD specification, ASAM OpenODD 1.0.0
     * projection and runtime ODD monitoring for the INC-DRIVING-002
     * driver-assistance candidate (VisionPilot on Eclipse S-CORE with AAOS
     * SDV). On 2026-12-01, the owner decided to start INC-ODD-001 and frame it
     * now. It builds on BL-DRIVING-002-P11, which keeps declared operating
     * conditions open as an accepted known limit
     * (gapDeclaredOperatingConditions). The System 1 physical space is a
     * European divided multi-lane highway corridor. That corridor has
     * right-hand traffic, at least two lanes per direction, clear lane
     * markings, no junctions, no vulnerable road users and a geofenced
     * authorized zone. Phase 2 onward and any bench readiness probe wait for a
     * further decision of the owner. This framing changes neither
     * INC-DRIVING-002 records, protected AEBS behavior, the platform stack nor
     * the governed product-line scope. All phases retain this identity. This
     * package holds Phase 0 and the Phase 1 concerns.
     */
  }

  requirement oddMonitoringProblem : ProblemStatement {
    subject oddMonitoringSubject : ODDMonitoringIncrement;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    doc /*
     * INC-DRIVING-002 (BL-DRIVING-002-P11) evaluated a camera-only
     * driver-assistance candidate in closed-loop simulation. It recorded the
     * candidate's operating limits only as prose in an open known limit
     * (gapDeclaredOperatingConditions). Those prose limits cover highways with
     * clear lane markings, fair weather and visibility, ego speed up to 70 mph
     * (about 113 km/h) and no roadwork. Reporting had to separate scenarios
     * outside those prose limits (SC-DRIVING-014 and SC-DRIVING-015) manually
     * instead of enforcing a formal ODD. Across DE4SDV, no feature increment
     * holds a restrictive SysML v2 ODD specification or a deterministic
     * ASAM OpenODD 1.0.0 projection. No increment holds an onboard runtime ODD
     * monitor that evaluates the Current Operational Domain (COD) fail-closed.
     * No monitor inhibits out-of-ODD engagement, triggers a bounded fallback
     * on runtime exit or reports exit cause to the driver.
     */
  }

  item oddMonitoringQuestion : IncrementEngineeringQuestion {
    doc /*
     * Take a restrictive SysML v2 ODD specification over measurable
     * Operational Domain (OD) attributes for a European divided highway
     * corridor, projected deterministically to ASAM OpenODD 1.0.0. Run an
     * onboard runtime ODD monitor on the Eclipse S-CORE path alongside the
     * INC-DRIVING-002 camera-only candidate in closed-loop highway scenarios.
     * Does the monitor classify the Current Operational Domain (COD) and
     * inhibit engagement when initially outside the ODD? Does it detect
     * runtime ODD exits and stale or unavailable observations fail-closed
     * within bounded simulation-time deadlines? Does it trigger a bounded
     * fallback without altering the protected AEBS path, and publish ODD state
     * and exit cause to the AAOS SDV guest? The model holds no formal ODD
     * predicates, no compliance-state deadlines and no fail-closed observation
     * criteria. Phase 5 derives the increment's requirements from Phase 4
     * stakeholder needs and from gapDeclaredOperatingConditions of
     * INC-DRIVING-002. A measured pass or fail for each requirement across
     * in-ODD, inhibition, exit, sensor-loss and recovery scenarios in
     * reproducible simulation answers this. A prose operating-conditions note
     * or an informal sunny-day run does not.
     */
  }

  item oddMonitoringDecision : IncrementLifecycleDecision {
    doc /*
     * Decide whether the SysML v2 ODD specification, ASAM OpenODD 1.0.0
     * projection and runtime ODD monitor meet their requirements in
     * closed-loop simulation. If they do, they establish DE4SDV's reusable ODD
     * modeling and monitoring pattern. Multi-member ODD variability, ML
     * out-of-distribution monitoring, lateral Minimal Risk Maneuver control,
     * hardware sensor calibration and ADR 0014 scope change control stay for
     * later increments. Otherwise, decide whether the pattern needs named
     * specification or architecture changes, or does not advance. The decision
     * rests on executed cases with a pass or a fail for each requirement
     * across in-ODD, out-of-ODD, boundary-exit and sensor-loss scenarios. A
     * fail stays a recorded result and is no reason to loosen an ODD bound,
     * deadline or scenario until the monitor meets it.
     */
  }

  part def ODDComplianceMonitorSystem {
    doc /*
     * Candidate System 1 boundary for a European divided multi-lane highway
     * corridor. That corridor has right-hand traffic, at least two lanes per
     * direction, clear lane markings, no junctions, no vulnerable road users
     * and a geofenced authorized zone. In: timestamped Current Operational
     * Domain (COD) observations across scenery, environment and subject
     * vehicle. Those observations cover roadway class, lane-marking state,
     * authorized zone status, precipitation, visibility range, illumination
     * and ego speed. Inputs also include perception input health,
     * sample-freshness metadata and activation requests for the
     * INC-DRIVING-002 candidate. Inside: COD evaluation against the
     * restrictive ODD specification, input-freshness supervision and
     * fail-closed compliance tracking (inODD, boundaryWarning, outOfODD,
     * unknownFailClosed) with recovery hysteresis. Inside also sits
     * pre-activation engagement gating, runtime exit fallback triggering and
     * exit-cause reporting. Out: engagement enable or inhibition gate, bounded
     * runtime fallback or disengagement trigger, and ODD state with exit cause
     * for driver notification. Five System 1 parts sit outside this boundary,
     * and none is an enabling system. Those parts are the INC-DRIVING-002
     * application, vehicle sensing, localization and actuation, the Eclipse
     * S-CORE path, the AAOS SDV guest and the protected AEBS path. Phases 1 to
     * 8 add concerns, operational context and states, capability
     * classification, needs, requirements and architecture. The ODD monitor is
     * a proposed System 1 capability for one configuration, not a member
     * product. This increment admits no member to the governed product-line
     * scope.
     */
  }
  part oddComplianceMonitorSystem : ODDComplianceMonitorSystem;

  /* Rule 5 of the increment workflow (dependency form, phase 9, owner
   * decision of 2026-12-06): INC-ODD-001 scopes one restrictive highway ODD
   * monitor for the INC-DRIVING-002 VisionPilot candidate. So
   * oddComplianceMonitorSystem depends on visionPilot, keeping the twelve
   * platform-neutral highway ODD requirements off Autoware AEBS members.
   * Whether a future scope decision takes runtime ODD monitoring as common
   * content or as an optional feature stays open
   * (gapODDProductLineAdmissionOpen). */
  dependency oddComplianceMonitorSystemOnVisionPilotFeature
    from oddComplianceMonitorSystem
    to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack::visionPilot;

  item oddMonitoringScope : IncrementScope {
    doc /*
     * This increment formalizes a restrictive SysML v2 ODD specification over
     * measurable Operational Domain (OD) attributes for a European divided
     * highway corridor. It projects that specification deterministically to
     * ASAM OpenODD 1.0.0 and monitor configuration. It evaluates an onboard
     * runtime ODD monitor alongside the INC-DRIVING-002 candidate on the
     * Eclipse S-CORE path with AAOS SDV driver notification. The scope covers
     * one configuration and at most thirteen requirements. An owner decision of
     * 2026-12-01 raised that proposal cap from ten for singular obligations
     * and Rule 5 isolation. Phase 5 derives those
     * requirements from Phase 4 stakeholder needs and from
     * gapDeclaredOperatingConditions of INC-DRIVING-002. Evidence comes from
     * nominal in-ODD, inhibition, exit, sensor-loss and recovery scenarios in
     * a reproducible closed-loop simulation bench in Phase 10. Every measured
     * latency, classification and exit verdict holds for the simulated
     * environment and configuration only. No physical sensor, on-road, safety,
     * SOTIF or compliance claim follows. A readiness probe comes before the
     * architecture rests on what it tests. Implementation is not part of this
     * framing slice.
     */
  }

  item oddSpecificationInScope : InScopeItem {
    doc /*
     * Restrictive SysML v2 ODD specification for the INC-DRIVING-002 candidate
     * on a geofenced European divided highway corridor. It covers
     * DE4SDV_OperationalDomain OD attributes (roadway class, lane markings,
     * zone status, precipitation, visibility, illumination, ego speed) and
     * perception health preconditions. Each bound declares an observability
     * source and exit strategy.
     */
  }
  item oddProjectionInScope : InScopeItem {
    doc /*
     * Deterministic projection from SysML v2 to ASAM OpenODD 1.0.0 artifacts,
     * monitor ruleset configuration and scenario tables. No hand-edited
     * parallel ODD specification copy exists.
     */
  }
  item oddRuntimeMonitorInScope : InScopeItem {
    doc /*
     * Onboard runtime ODD monitor on Eclipse S-CORE evaluating COD samples
     * into fail-closed states (inODD, boundaryWarning, outOfODD,
     * unknownFailClosed). It gates pre-activation, triggers bounded fallback
     * on exit or stale inputs, and keeps the protected AEBS path independent.
     */
  }
  item oddDriverNotificationInScope : InScopeItem {
    doc /*
     * Publication of ODD compliance state, activation inhibition reason and
     * runtime exit cause over Eclipse S-CORE to AAOS SDV, distinct from the
     * independent AEBS collision warning.
     */
  }
  item oddVerdictEvidenceInScope : InScopeItem {
    doc /*
     * Measured pass or fail verdicts for at most thirteen requirements across
     * in-ODD, inhibition, exit, sensor-loss and recovery scenarios in highway
     * simulation. Each verdict binds to the projected ODD specification,
     * monitor configuration, scenarios, simulator build and commit revision.
     */
  }

  item oddFullTaxonomyOutOfScope : OutOfScopeItem {
    doc /*
     * Exhaustive modeling of ISO 34503 or ASAM OpenODD 1.0.0 attributes beyond
     * the bounded measurable subset bound to requirements and verification
     * cases in this increment.
     */
  }
  item oddOodOmsMonitoringOutOfScope : OutOfScopeItem {
    doc /*
     * Machine-learning out-of-distribution (OOD) monitoring,
     * out-of-model-scope (OMS) monitoring and onboard vision-language ODD
     * perception. These stay candidates for later increments or offline
     * System 2 dataset auditing.
     */
  }
  item oddDriverMonitoringOutOfScope : OutOfScopeItem {
    doc /*
     * Driver attention monitoring, hands-on-wheel supervision, takeover
     * readiness scoring and driver override ergonomics.
     */
  }
  item oddMrmVehicleControlOutOfScope : OutOfScopeItem {
    doc /*
     * Full Minimal Risk Maneuver (MRM) lateral lane-change planning to a
     * highway shoulder beyond a bounded fallback or disengagement trigger;
     * candidate for a later increment.
     */
  }
  item oddAEBSModificationOutOfScope : OutOfScopeItem {
    doc /*
     * Any change to the protected Autoware AEBS application, its emergency
     * command path independence or its verification criteria.
     */
  }
  item oddProductLineVariabilityOutOfScope : OutOfScopeItem {
    doc /*
     * Multi-member ODD product-line comparison (such as camera-only versus
     * LiDAR-plus-camera envelopes) and governed product-line scope admission
     * under ADR 0014; candidate for a later increment.
     */
  }
  item oddOnRoadAndSensorsOutOfScope : OutOfScopeItem {
    doc /*
     * On-road vehicle operation, physical meteorological or perception sensor
     * hardware calibration and hardware-in-the-loop timing characterization.
     */
  }
  item oddSafetyComplianceOutOfScope : OutOfScopeItem {
    doc /*
     * Any safety case, ASIL allocation or SOTIF release argument. Any ISO
     * 26262, ISO 21448, ISO/PAS 8800, ISO 34503, ASAM OpenODD, UNECE R152 or
     * ADS compliance, homologation, type approval or certification claim.
     */
  }

  part oddMonitoringVerificationEnvironment : System2EngineeringAndAssuranceSystem {
    doc /*
     * A CARLA closed-loop simulation bench on the OpenDRIVE-pinned highway map
     * Town06_Opt stands in for the European divided highway corridor. The
     * bench reuses Town06_Opt from the INC-DRIVING-002 bench for its highway
     * straights, gentle bends and off-ramp exits. System 2 enablers include
     * deterministic SysML-to-ASAM OpenODD 1.0.0 and monitor-ruleset projection
     * scripts. They also include scenario definitions for in-ODD driving,
     * pre-activation inhibition, weather and illumination ramps, speed or zone
     * exits and perception-loss faults. The CARLA server, cloud hosts,
     * weather and zone injectors, AAOS SDV capture, recordings and fail-closed
     * evaluators are also System 2 enablers. None of them is a vehicle feature
     * or part of System 1. A readiness probe verifies weather, visibility and
     * zone observability on Town06_Opt before architecture commitment. This
     * framing builds no bench code.
     */
  }

  item asmODDBuildsOnDrivingBaseline : IncrementAssumption {
    doc /*
     * Builds on the baselined INC-DRIVING-002 (BL-DRIVING-002-P11) camera-only
     * driver-assistance context, Eclipse S-CORE path, AAOS SDV warning
     * boundary and gapDeclaredOperatingConditions. This framing neither
     * reopens nor alters any BL-DRIVING-002-P11 record or verdict.
     */
  }
  item asmODDSimulatedWorldStandsIn : IncrementAssumption {
    doc /*
     * Closed-loop CARLA simulation on Town06_Opt with repeatable weather,
     * illumination, zone and sensor-fault injection stands in for the European
     * highway corridor at the bench level. It gives no physical weather, real
     * sensor, real GNSS map-matching or on-road evidence. Every measured
     * verdict belongs to that simulated environment and configuration only.
     */
  }
  item asmODDDeclaredBoundsSufficientForIncrement : IncrementAssumption {
    doc /*
     * Seven measurable OD attributes from DE4SDV_OperationalDomain paired with
     * perception health metadata and fail-closed handling suffice to evaluate
     * deterministic ODD monitoring for one configuration. Those attributes are
     * roadway class, lane-marking state, operational zone status,
     * precipitation, visibility range, ambient illumination and ego speed. A
     * readiness probe verifies that each selected attribute can be driven and
     * read on Town06_Opt before Phase 6 architecture depends on it. If any
     * attribute cannot, the owner decides how the increment goes on.
     */
  }

  item gapODDNumericBoundsAndDeadlinesOpen : IncrementGap {
    doc /*
     * gapDeclaredOperatingConditions of INC-DRIVING-002 states prose limits
     * for VisionPilot. Those limits cover highways, clear lane markings, fair
     * weather, visibility, speed up to 70 mph (113 km/h) and no roadwork. It
     * sets no formal predicates, exit-detection deadlines, freshness limits or
     * recovery hysteresis rules. Phase 5 derives concrete numeric thresholds,
     * deadlines and fail-closed criteria with explicit simulation-time
     * bindings.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * Phase 5 defines explicit ODD bounds, deadlines, freshness and recovery
     * rules across REQ-ODD-001 to REQ-ODD-013, and Phase 10 verifies all
     * thirteen in odd-live-20261206. The record stays so earlier references
     * keep their subject.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }
  item gapODDObservabilityOracleVsOnboard : IncrementGap {
    doc /*
     * In simulation, precipitation, visibility range, illumination, roadway
     * class and zone status can come from a world or map-zone feed instead of
     * onboard camera estimation. How System 1 separates onboard observable
     * inputs from System 2 world-state injection is open for Phases 2, 6 to 8
     * and the readiness probe. How bench-injected environmental feeds stay
     * bounded against overclaiming onboard weather perception stays open
     * there too.
     *
     * At the baseline decision: accepted as a known limit, open in this
     * baseline. System 1 isolates onboard speed and perception inputs
     * (mw::com 7421) from external CARLA telemetry (mw::com 7422). Onboard
     * meteorological perception remains outside this baseline.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }
  item gapODDFallbackMechanismOpen : IncrementGap {
    doc /*
     * Which bounded System 1 fallback response governs an outOfODD or
     * unknownFailClosed transition is open for Phases 5 to 8. Candidate
     * options are engagement inhibition, bounded longitudinal deceleration
     * over Eclipse S-CORE or controlled disengagement with handover request
     * while keeping AEBS independent.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * Phase 5 selects controlled disengagement with driver notification over
     * Eclipse S-CORE, leaving independent AEBS unaltered. Phase 10 verifies
     * VC-ODD-005, VC-ODD-007, VC-ODD-011 and VC-ODD-012 in odd-live-20261206.
     * Lateral Minimal Risk Maneuver control belongs to a later increment.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }
  item gapODDOpenODDProjectionContractOpen : IncrementGap {
    doc /*
     * Which ASAM OpenODD 1.0.0 schema subset DE4SDV projects from SysML v2 is
     * open for Phases 6 to 8 and Phase 10. The YAML or JSON layout stays open
     * there too. The projection keeps SysML v2 as the single source of truth
     * with no hand-edited mirror files.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * Phase 8 and Phase 10 establish deterministic ADR 0011 JSON projection
     * into highway_corridor.openodd.json with zero committed copies. Clean
     * checkout at commit 7ecb7ac8 reproduces SHA-256 acc96cee... with zero
     * mismatches (VC-ODD-001, VC-ODD-013).
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }
  item gapODDCameraPathLossCarryover : IncrementGap {
    doc /*
     * INC-DRIVING-002 baseline (BL-DRIVING-002-P11) left open camera-image
     * loss during the first 5 s of a run on the S-CORE GPU host
     * (GAP-DRIVING-014). How the ODD monitor distinguishes startup warm-up
     * from runtime perception loss is open for Phase 5 criteria, the
     * readiness probe and Phase 10. That rule keeps Phase 10 verdicts free of
     * startup-induced inconclusive results.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * Phase 5 sets unknownFailClosed startup warm-up until 3.0 s to 3.5 s of
     * valid in-ODD samples (REQ-ODD-006, REQ-ODD-010). Phase 10 verifies all
     * twelve startup warm-ups cleanly in odd-live-20261206. GAP-DRIVING-014
     * itself stays in INC-DRIVING-002.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }
  item gapODDHmiPresentationBoundaryOpen : IncrementGap {
    doc /*
     * How AAOS SDV presents ODD state, inhibition reason and exit cause is
     * open for Phases 2 and 6 to 8. That presentation must not collide with
     * the independent AEBS collision warning (gapDriverHmiInProductLine).
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * Phases 2 and 6 to 8 define the one-way path over mw::com 7424 and
     * SOME/IP 0x4df4 (TCP 30514), separate from collision warning 0x4df1.
     * Phase 10 verifies VC-ODD-008 and VC-ODD-009. Runtime IVI APK install
     * stays deferred in GAP-ODD-002 and GAP-ODD-003.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }
  item gapODDProductLineAdmissionOpen : IncrementGap {
    doc /*
     * Meeting simulation criteria for one camera-only configuration leaves
     * multi-member ODD variability (such as camera-only versus
     * LiDAR-plus-camera envelopes) outside this increment. ML OOD and OMS
     * monitoring, lateral Minimal Risk Maneuver control, sensor calibration
     * and ADR 0014 scope admission also stay outside. Any scope promotion
     * waits for a separate owner decision.
     *
     * At the baseline decision: deferred to a later increment. This baseline
     * establishes the single-configuration ODD pattern as a candidate. It
     * does not admit ODD-CONFIG-001 or runtime ODD monitoring to governed
     * product-line scope under ADR 0014. Multi-member ODD variability, ML OOD
     * or OMS monitoring, lateral MRM control and sensor calibration wait for
     * later increments.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item oddMonitoringCharter : IncrementCharter {
    ref occurrence :>> increment = oddMonitoringIncrement;
    ref part :>> systemOfInterest = oddComplianceMonitorSystem;
    attribute :>> owner = "Orkun Yilmaz";
    attribute :>> applicablePhases = (
      MethodPhase::phase0_incrementFraming,
      MethodPhase::phase1_concernFraming,
      MethodPhase::phase2_operationalContext,
      MethodPhase::phase3_capabilityClassification,
      MethodPhase::phase4_needs,
      MethodPhase::phase5_requirements,
      MethodPhase::phase6_functionalArchitecture,
      MethodPhase::phase7_logicalArchitecture,
      MethodPhase::phase8_physicalRealization,
      MethodPhase::phase9_variabilityConfiguration,
      MethodPhase::phase10_vvEvidence,
      MethodPhase::phase11_baseline
    );
    attribute :>> expectedArtifacts = (
      "DE4SDV_ODDMonitoringFraming",
      "DE4SDV_ODDMonitoringOperationalContext",
      "DE4SDV_ODDMonitoringCapabilityClassification",
      "DE4SDV_ODDMonitoringNeedsRequirements",
      "DE4SDV_ODDMonitoringFunctionalArchitecture",
      "DE4SDV_ODDMonitoringLogicalArchitecture",
      "DE4SDV_ODDMonitoringPhysicalSoftwareRealization",
      "DE4SDV_ODDMonitoringVariabilityConfiguration",
      "DE4SDV_ODDMonitoringVerificationEvidence"
    );
    attribute :>> expectedReviewEvidence = (
      "owner confirmation of the engineering question, physical space and scope",
      "independent review of the System 1 and System 2 boundary and the nonclaims",
      "repository, smoke and focused regression checks on the reviewed changes",
      "exact-head licensed SysML validation and Syside-generated framing view"
    );
    doc /*
     * Expected artifacts name only content present now, not future packages.
     * Review evidence is expected, not asserted available by this declaration.
     */
  }

  dependency scopeToODDMonitoringQuestion
    from oddMonitoringScope to oddMonitoringQuestion;
  dependency oddMonitoringQuestionToProblem
    from oddMonitoringQuestion to oddMonitoringProblem;
  dependency oddMonitoringBuildsOnDrivingBaseline
    from asmODDBuildsOnDrivingBaseline to driverAssistanceBaselineDecision;
  dependency oddMonitoringAddressesDeclaredConditionsGap
    from oddMonitoringProblem to gapDeclaredOperatingConditions;

  concern oddMonitoringBoundary : IncrementBoundaryConcern {
    subject increment : ODDMonitoringIncrement;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    doc /*
     * Systems engineers and verification engineers need the Phase 0 framing
     * proposal kept distinct from realized, tested or accepted scope. They
     * also need the deterministic ODD monitor kept distinct from ML
     * out-of-distribution or internal model-scope monitors. Closed-loop
     * simulation verdicts on a synthetic highway map must stay distinct from
     * physical sensor, on-road, safety, SOTIF or compliance claims.
     */
  }

  /* Phase 1: one concern per question of the in-scope items, held by the
   * parties whose interest it states, not only by the roles that check the
   * answer. Each is typed by the SAF concern that asks its question and names
   * the view of a later phase that answers it; that is the viewpoint selection
   * of this phase. The framing viewpoint frames all of them, and a view of a
   * later phase that answers a concern frames it as well. */
  concern oddHighwayAvailabilityConcern : OperationalCapabilityConcern {
    doc /*
     * oddSpecificationInScope and oddRuntimeMonitorInScope, operational part.
     * Vehicle occupants and road users need automated highway driving
     * assistance to engage only inside its declared highway corridor and
     * operating conditions. They also need the vehicle to withdraw assistance
     * predictably when conditions leave that envelope or observations stop,
     * and to inform the occupant why. This concern states what they expect,
     * not how well the system meets it. No on-road, safety, SOTIF or
     * product-line admission claim follows from it. Answered by the
     * operational story of phase 2.
     */
    subject;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
  }

  concern oddOperationalStateConcern : OperationalStateConcern {
    doc /*
     * oddSpecificationInScope, operational states part. Systems engineers and
     * safety experts need to see which operational states govern highway
     * operation across roadway, lane markings, zone, weather, visibility,
     * illumination and speed. They need to see which operational processes
     * each state allows, such as engagement, nominal highway assistance or
     * bounded exit transition. They also need to see which operational states
     * follow an operating-condition change. Numeric bounds stay open for phase
     * 5 (gapODDNumericBoundsAndDeadlinesOpen). Separating onboard observations
     * from external world feeds stays open for phases 2 and 6 to 8
     * (gapODDObservabilityOracleVsOnboard). No safety or SOTIF argument
     * follows from it. Answered by the operational state view of phase 2.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder safetyExpert : SafetyExpert;
  }

  concern oddFailClosedMonitorStateConcern : SystemStateConcern {
    doc /*
     * oddRuntimeMonitorInScope, mode and state part. Safety experts and
     * systems engineers need to see the fail-closed compliance states of the
     * runtime monitor, independent of the realizing platform. Those states
     * span nominal compliance, boundary warning, exit and unknown fail-closed.
     * They need to see which monitor functions depend on each state, covering
     * engagement gating, stale-input handling, fallback triggering and
     * recovery hysteresis. Exit deadlines, freshness limits and startup
     * warm-up rules stay open for phase 5 (gapODDNumericBoundsAndDeadlinesOpen,
     * gapODDCameraPathLossCarryover). Bounded fallback choice stays open for
     * phases 5 to 8 (gapODDFallbackMechanismOpen). No safety or SOTIF argument
     * follows from it. Answered by the system state view of phase 6.
     */
    subject;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  concern oddBoundaryObservationExchangeConcern : SystemContextExchangeConcern {
    doc /*
     * oddRuntimeMonitorInScope and oddDriverNotificationInScope, exchange
     * part. Systems engineers and safety experts need to see which external
     * entities exchange operating-condition observations, health metadata,
     * activation requests, fallback triggers and driver notifications. They
     * need to see how onboard observable inputs stay distinct from external
     * world-state feeds (gapODDObservabilityOracleVsOnboard). They also need
     * to see how driver ODD notifications stay distinct from collision
     * warnings (gapODDHmiPresentationBoundaryOpen). Response deadlines and
     * bounded fallback behavior stay open for phases 5 to 8
     * (gapODDNumericBoundsAndDeadlinesOpen, gapODDFallbackMechanismOpen). No
     * on-road or safety claim follows from it. Answered by the system process
     * of phase 6.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder safetyExpert : SafetyExpert;
  }

  concern oddMonitorRealizationStructureConcern : PhysicalStructureConcern {
    doc /*
     * oddSpecificationInScope and oddRuntimeMonitorInScope, structure part.
     * System architects and product-line engineers need to see which physical
     * and software elements realize the runtime ODD monitor
     * (asmODDBuildsOnDrivingBaseline). They need to see each element's role on
     * the reused INC-DRIVING-002 configuration and which element loads the
     * projected ruleset (gapODDOpenODDProjectionContractOpen). System 2
     * projection scripts and simulation enablers stay outside this System 1
     * structure. Multi-member ODD variability and governed product-line scope
     * admission stay outside this increment (gapODDProductLineAdmissionOpen).
     * No hardware sensor or on-road claim follows from it. Answered by the
     * physical structure definition of phase 8.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder productLineEngineer : ProductLineEngineer;
  }

  concern oddScoreMonitorAndNotificationPathConcern : PhysicalInternalExchangeConcern {
    doc /*
     * oddRuntimeMonitorInScope and oddDriverNotificationInScope, path part.
     * System architects and systems engineers need to see which physical roles
     * exchange COD observations, engagement gates and fallback triggers over
     * Eclipse S-CORE. They need to see how ODD state, inhibition reason and
     * exit cause reach the AAOS SDV guest beside the INC-DRIVING-002
     * candidate. That path must keep ODD notifications separate from the
     * independent AEBS collision warning (gapODDHmiPresentationBoundaryOpen)
     * and keep the protected AEBS path unaltered. Bounded fallback selection
     * and world-feed boundary handling stay open for phases 5 to 8
     * (gapODDFallbackMechanismOpen, gapODDObservabilityOracleVsOnboard). No
     * hardware sensor or on-road claim follows from it. Answered by the view
     * of the claimed path in phase 8.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  concern oddVerdictAndProjectionAssuranceConcern : ArgumentationAssuranceConcern {
    doc /*
     * oddVerdictEvidenceInScope and oddProjectionInScope. Product-line
     * engineers and verification engineers need the lifecycle decision to rest
     * on a measured pass or fail verdict for each requirement. Those verdicts
     * must cover in-ODD, inhibition, exit, sensor-loss and recovery scenarios
     * in highway simulation. Each verdict must bind to the SysML-projected
     * ASAM OpenODD 1.0.0 artifact, monitor ruleset, scenario table, simulator
     * build and commit revision (gapODDOpenODDProjectionContractOpen). No
     * hand-edited parallel ODD copy may exist. Every measured result holds for
     * simulated driving on Town06_Opt and one configuration only
     * (asmODDSimulatedWorldStandsIn,
     * asmODDDeclaredBoundsSufficientForIncrement). Startup camera-path image
     * loss stays open for phase 5 criteria, the readiness probe and phase 10
     * (gapODDCameraPathLossCarryover). A fail stays a recorded result, and no
     * hardware sensor, on-road, safety, SOTIF or product-line admission claim
     * follows (gapODDProductLineAdmissionOpen). Answered by the argumentation
     * assurance view of phase 10.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  item oddMonitoringBaselineDecision : IncrementBaselineDecision {
    doc /*
     * BL-ODD-001-P11. The baseline of INC-ODD-001 accepts the highway ODD
     * monitoring increment as built. It covers Phases 0 to 10 (ODD-CONFIG-001)
     * and the pure-SysML-projected ADR 0011 exporter and runtime bench at
     * merged commit 7ecb7ac8 (tested commit 595eb71e, tree e5735996). The
     * bench runs CARLA 1.0-14ac3b1a5 on Town06_Opt and native C++20 Eclipse
     * S-CORE 0.6.0 mw::com binaries (services 7420 to 7425). It also runs
     * Enforcing AAOS SDV guests (CP2A.260605.016) over SOME/IP 0x4df4 (TCP
     * 30514).
     *
     * This answers oddMonitoringDecision by the owner decision of 2026-12-06.
     * The baseline establishes DE4SDV's SysML v2 ODD specification, ASAM
     * OpenODD 1.0.0 JSON projection, and Eclipse S-CORE runtime ODD monitor as
     * a candidate for ODD-CONFIG-001. It does not admit ODD-CONFIG-001 or
     * runtime ODD monitoring to governed product-line scope under ADR 0014.
     * Product-line admission waits for later increments covering multi-member
     * ODD variability, VisionPilot internal gate wiring (GAP-ODD-001), and
     * IVI APK installation (GAP-ODD-002). It also waits for ML OOD or OMS
     * monitoring, lateral Minimal Risk Maneuver control, and physical sensor
     * calibration. Stakeholder validation (SC-ODD-007 to SC-ODD-016) and ADR
     * 0014 scope change control wait as well.
     *
     * The evidence it accepts: campaign odd-live-20261206 at merged commit
     * 7ecb7ac8 (EVID-ODD-001 to EVID-ODD-022). That campaign covers all 21
     * judged Town06_Opt runs across SC-ODD-001 to SC-ODD-006 under unmodified
     * 7ecb7ac8 evaluators, independent V&V audit, and clean-checkout hash
     * reproduction. All thirteen verification cases (VC-ODD-001 to
     * VC-ODD-013) yield verdict pass (passBoundedVerification) within the
     * simulated Town06_Opt claim boundary. All 1,372 COD samples match the
     * reference oracle one-to-one with 10.179 ms worst evaluation latency
     * (limit <= 100 ms), zero collisions, and 0.0 weather readback error.
     * All 33 engagement gates match standalone odd_candidate_gate_consumer
     * (0/21 mismatches). All 60 status frames traverse mw::com 7424 and
     * 0x4df4 (21/21 accepted sdv_core_cf TCP subscriptions, 0 rejections,
     * 0x4dee to 0x4df3 unchanged). Static inspection and bus traces show zero
     * hard-coded overrides, zero parallel ODD copies, and zero static or
     * runtime AEBS writes. Clean-checkout projection at commit 7ecb7ac8
     * reproduces highway_corridor.openodd.json SHA-256 acc96cee... and 11/11
     * runtime configs with zero mismatches.
     *
     * Accepted as a known limit, open in this baseline: external CARLA
     * telemetry on mw::com 7422 stands in for onboard weather perception
     * (gapODDObservabilityOracleVsOnboard).
     *
     * Deferred to a later increment: multi-member ODD variability, ML OOD or
     * OMS monitoring, lateral MRM control, sensor calibration, and ADR 0014
     * scope admission (gapODDProductLineAdmissionOpen). VisionPilot internal
     * score_interface gate wiring stays deferred in
     * gapODDCandidateGateConsumerUnbuilt (GAP-ODD-001). Installing the
     * compiled IVI APK on sdv_ivi_cf stays deferred in
     * gapODDStatusGuestBrokerAndAppUnbuilt (GAP-ODD-002). Residual System 2
     * bench limits and planned phase 4 validation (SC-ODD-007 to SC-ODD-016)
     * stay deferred in gapODDVerificationEnvironmentOpen (GAP-ODD-003).
     *
     * Withdrawn at the baseline decision: five framing gaps whose premises no
     * longer hold after phases 5 to 10. Records stay so earlier references
     * keep their subject: gapODDNumericBoundsAndDeadlinesOpen,
     * gapODDFallbackMechanismOpen, gapODDOpenODDProjectionContractOpen,
     * gapODDCameraPathLossCarryover, and gapODDHmiPresentationBoundaryOpen.
     *
     * No onboard meteorological perception, hardware sensor, on-road,
     * operational validation, safety, SOTIF, freedom-from-interference,
     * compliance, type-approval, certification, homologation, or product-line
     * admission claim follows from this baseline. Every verdict holds for the
     * executed Town06_Opt configuration only (asmODDSimulatedWorldStandsIn).
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }

  view oddMonitoringFramingView {
    viewpoint oddMonitoringFramingViewpoint : IncrementFramingViewpoint {
      frame oddMonitoringBoundary;
      frame oddHighwayAvailabilityConcern;
      frame oddOperationalStateConcern;
      frame oddFailClosedMonitorStateConcern;
      frame oddBoundaryObservationExchangeConcern;
      frame oddMonitorRealizationStructureConcern;
      frame oddScoreMonitorAndNotificationPathConcern;
      frame oddVerdictAndProjectionAssuranceConcern;
    }
    expose ODDMonitoringIncrement;
    expose oddMonitoringIncrement;
    expose oddMonitoringProblem;
    expose oddMonitoringQuestion;
    expose oddMonitoringDecision;
    expose oddMonitoringBaselineDecision;
    expose oddComplianceMonitorSystem;
    expose oddMonitoringScope;
    expose oddMonitoringBoundary;
    expose oddHighwayAvailabilityConcern;
    expose oddOperationalStateConcern;
    expose oddFailClosedMonitorStateConcern;
    expose oddBoundaryObservationExchangeConcern;
    expose oddMonitorRealizationStructureConcern;
    expose oddScoreMonitorAndNotificationPathConcern;
    expose oddVerdictAndProjectionAssuranceConcern;
    expose oddSpecificationInScope;
    expose oddProjectionInScope;
    expose oddRuntimeMonitorInScope;
    expose oddDriverNotificationInScope;
    expose oddVerdictEvidenceInScope;
    expose oddFullTaxonomyOutOfScope;
    expose oddOodOmsMonitoringOutOfScope;
    expose oddDriverMonitoringOutOfScope;
    expose oddMrmVehicleControlOutOfScope;
    expose oddAEBSModificationOutOfScope;
    expose oddProductLineVariabilityOutOfScope;
    expose oddOnRoadAndSensorsOutOfScope;
    expose oddSafetyComplianceOutOfScope;
    expose oddMonitoringCharter;
    expose oddMonitoringVerificationEnvironment;
    expose asmODDBuildsOnDrivingBaseline;
    expose asmODDSimulatedWorldStandsIn;
    expose asmODDDeclaredBoundsSufficientForIncrement;
    expose gapODDNumericBoundsAndDeadlinesOpen;
    expose gapODDObservabilityOracleVsOnboard;
    expose gapODDFallbackMechanismOpen;
    expose gapODDOpenODDProjectionContractOpen;
    expose gapODDCameraPathLossCarryover;
    expose gapODDHmiPresentationBoundaryOpen;
    expose gapODDProductLineAdmissionOpen;
    render asTreeDiagram;
  }
}
