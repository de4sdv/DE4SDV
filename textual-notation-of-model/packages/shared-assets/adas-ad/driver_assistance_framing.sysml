/*
 * Shared driver-assistance boundary for VisionPilot, its concerns and its
 * link to the visionPilot feature. Scope labels in the concerns refer to
 * the original work at baseline/pre-mbple-consolidation-2026-12. See
 * configuration-management/baselines/bl-driving-002-p11.md for the decision.
 * This move adds no implementation, no runtime result, no product-line
 * admission and no compliance claim. S1 applies only to the modified build
 * and simulated configuration that ran.
 *
 * On 2026-11-22 the owner approved the exact text of a comment on pull request
 * 427 of VisionPilot, and DE4SDV posted it. The driving folder's upstream
 * record (upstream.md, Upstream contact) states what it reports, what it asks
 * and what it leaves out; gapUpstreamContactAndRights records it after the
 * baseline and stays deferred: the upstream comment decision of 2026-11-22.
 */
package DE4SDV_DriverAssistanceFraming {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_MethodViewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;

  part def DriverAssistanceSystem {
    doc /*
     * Candidate System 1 boundary. In: the front-camera image and the vehicle
     * speed. Inside: perception of the lane and of the closest object in the
     * path, speed and steering planning, and the warning and braking decision.
     * Out: the driving command and the warning request. Two parts of System 1
     * sit outside this boundary, and neither is an enabling system:
     * - the Eclipse S-CORE path, which carries the driving command to the
     *   actuation and the warning request to the AAOS SDV;
     * - the AAOS SDV, which gives the driver the collision warning on its
     *   display and as a sound.
     *
     * Phases 6 to 8 decide their realization. The candidate is a proposed
     * application system, not a member product: this increment admits no
     * member to the governed product-line scope. Phases 2 and 3 add the
     * actors, the interfaces and the product-line classification.
     */
  }
  part candidateDriverAssistanceSystem : DriverAssistanceSystem;
  /* Rule 5 of the increment workflow, in its dependency form, declared with
   * the system of interest (phase 9): the candidate enters a member product
   * only with the feature visionPilot, which phase 9 added to the feature
   * model. Its requirements follow it; a requirement links a feature of its
   * own only for what this subject does not bring. */
  dependency assistanceSystemOnVisionPilotFeature
    from candidateDriverAssistanceSystem
    to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack::visionPilot;

  item asmSimulatorPathUsable : IncrementAssumption {
    doc /*
     * The closed-loop simulator path that the application documents works
     * with the simulator release of the driving bench. The application's
     * commands can be taken from that path without changing its decision
     * logic. A readiness probe tests this first.
     */
  }
  item asmProcessorInferenceSufficient : IncrementAssumption {
    doc /*
     * The application's networks run on a processor alone, without a
     * graphics card, fast enough for its control cycle in closed loop. A
     * readiness probe measures this on the bench host before the bench
     * topology rests on it.
     */
  }
  item asmBenchReuse : IncrementAssumption {
    doc /*
     * These parts of the closed-loop driving increment can carry a second
     * application:
     * - the Eclipse S-CORE command path, the actuation adapter, and the path
     *   to the AAOS SDV display;
     * - the evaluator structure of its bench.
     *
     * They are reuse candidates. Their results for the first application are
     * not evidence for this one. That increment built its path to the display
     * to show the driving state, with no deadline for its delivery. Whether
     * the path carries a warning in time is for a readiness probe or Phase 7
     * to show.
     */
  }
  item asmSimulatedConfigurationStandsIn : IncrementAssumption {
    doc /*
     * The simulated vehicle, its brakes, the road surface, and the simulated
     * target serve as substitutes. They stand in for the vehicle, the surface,
     * and the test target that the source regulation prescribes. A verdict
     * holds for that simulated configuration only.
     */
  }

  item gapVehicleTargetCriteria : IncrementGap {
    doc /*
     * The regulation-derived criteria of record cover the pedestrian and the
     * bicycle target. None exists for a vehicle target. The AEBS model records
     * four sets of criteria as undefined:
     * - its detection criteria for a vehicle target;
     * - the timing, modality, and observability of its collision warning;
     * - the activation conditions and braking demand profile of its emergency
     *   braking;
     * - its non-activation and false-reaction constraints.
     *
     * It defers the promotion of quantified thresholds into System 1
     * obligations. Phase 5 has to derive the criteria with their provenance.
     * They cover the approach speeds, the target's speed, the time of the
     * warning before the braking, the braking demand, and the speed at impact.
     * For the two scenarios without a reaction, the regulation lists
     * false-reaction scenarios for an assessment and gives their parameters as
     * guidance, not as a test. Phase 5 has to select the two and to state
     * their criterion. It also has to state whose obligation each criterion
     * is.
     *
     * At the baseline decision: phase 5 derived the criteria for a vehicle
     * target with their provenance and each criterion's owner
     * (vehicleTargetCriteriaFixedInPhase5). The cases of phase 10 read them.
     * The AEBS model still records its criteria for a vehicle target as
     * undefined, and no verdict covers what a simulation cannot show of a
     * criterion. Deferred to a later increment: taking the criteria into the
     * obligations of the product line.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapNoSeparateEmergencyFunction : IncrementGap {
    doc /*
     * At the inspected revision the application marks its forward-collision
     * warning and its emergency braking from the acceleration that its speed
     * planner computes. It has no emergency function apart from that planner.
     * Whether the candidate's braking can stand for the common capability, or
     * the platform has to add an independent function, is open. The lifecycle
     * decision turns on it. The product line also holds the independence of
     * the protected emergency command path as common content. How a candidate
     * whose braking leaves in its one driving command keeps that independence
     * is open as well.
     *
     * At the baseline decision: the realization answers the gap for this
     * candidate (phase8EmergencyFunctionAnswered). The warning and emergency
     * braking come from the one planned acceleration and leave in the one
     * driving command. The candidate realizes no independent protected
     * emergency command path (counterClaimNoIndependentEmergencyPath).
     *
     * Cases judging that braking:
     * - VC-DRIVING-036 and VC-DRIVING-037 fail. In the five judged runs of
     *   SC-DRIVING-012, the candidate commanded no deceleration stronger than
     *   0.46 m/s² before contact with the stationary target.
     * - VC-DRIVING-042 fails, because in those same runs the candidate started
     *   no warning request.
     * - VC-DRIVING-041 is inconclusive by the rule on dropped images.
     *
     * Deferred to a later increment: whether the candidate's braking can stand
     * for the common capability is for the member decision.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapWarningOutput : IncrementGap {
    doc /*
     * At the inspected revision the application writes its steering and its
     * acceleration to its vehicle interface. That interface carries no
     * warning. The warnings go to the application's own visualization and to
     * its own data log, each only when it is switched on. A warning request at
     * the system boundary, which the AAOS SDV needs, is an output that the
     * application does not have. Whether it can be added without a change to
     * the application's decision logic is open. The data log can give the
     * evaluators a record of the warnings, not the warning for the driver.
     *
     * At the baseline decision: the warning request leaves the candidate
     * through the hand-off that phase 8 placed (phase8WarningOutputPlaced), a
     * change that upstream has not merged. Cases judging the warning request:
     * VC-DRIVING-042 fails, since in the five judged runs of SC-DRIVING-012
     * the candidate started no warning request. VC-DRIVING-040 and
     * VC-DRIVING-043 are inconclusive by the rule on dropped images. The
     * inspected revision has no warning output of its own; whether upstream
     * takes the hand-off is open until its maintainers have seen the draft
     * (gapUpstreamContactAndRights). Deferred to a later increment.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapCandidateBehaviorUnverified : IncrementGap {
    doc /*
     * S1 covers the modified build only. Its verdicts do not apply to the
     * unmodified application or to a later build. A build that carries a
     * change which upstream has not merged is a different candidate, and its
     * verdicts are reported apart.
     *
     * At the baseline decision: the judged session S1 of 2026-11-21 gives the
     * first closed-loop results of record of the candidate on the DE4SDV bench.
     * Every verdict is of build 014e0e7a with the DE4SDV S-CORE interface and
     * the visualization recorder. Upstream has not merged those changes
     * (phase8CandidateBuildCarriesTheSCOREInterface,
     * phase8VisualizationRecorderPlaced, counterClaimBuildWithUnmergedChanges).
     * The inspected revision without them has run on no DE4SDV bench. Accepted
     * as a known limit; the gap stays open.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }
  item gapScoreIntegration : IncrementGap {
    doc /*
     * The application is one process with its own loop. At the inspected
     * revision it has no binding to Eclipse S-CORE communication and no S-CORE
     * supervision. How its driving command, its warning request and its state
     * enter the S-CORE path without a bypass is open. Phases 6 to 8 decide it
     * after a readiness probe.
     *
     * At the baseline decision: the candidate's process is an Eclipse S-CORE
     * application through the DE4SDV S-CORE interface module. The Launch
     * Manager starts and supervises it (phase8ScoreIntegrationPlaced). Its
     * driving command and warning request enter the S-CORE path at the process
     * boundary. The readiness items that phase 8 left open went on as
     * GAP-DRIVING-014. The cases that judge the path: VC-DRIVING-038 and
     * VC-DRIVING-043, each inconclusive by the rule on dropped images. The
     * stop clause of VC-DRIVING-038 is inconclusive by the same rule. 32
     * dropped camera images fall inside its judged window, from 2855.010 s to
     * 2897.010 s of simulation time. The stop came at about 2870.36 s, so
     * 26.65 s of ticks follow it. The module is a change that upstream has not
     * merged, and the inspected revision has no S-CORE binding of its own.
     * Deferred to a later increment: its take-up upstream.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapCameraImageAndGeometry : IncrementGap {
    doc /*
     * The README of the application's object-detection network names the
     * dataset that the network is trained on. The simulator's images are not
     * images of that dataset. Whether the application detects the simulated
     * target at the distances that the criteria need is not known. Its
     * distance estimate depends on a camera calibration that has to match the
     * simulated camera.
     *
     * At the baseline decision: the cases read the candidate on rendered camera
     * images, with the calibration of the simulated camera. A fail that a
     * mismatch of the image or of the calibration may explain stays a fail. S1
     * does not show whether target detection at the distances the criteria
     * need explains the fails of VC-DRIVING-036, VC-DRIVING-037, and
     * VC-DRIVING-042. Nor does S1 show whether the calibration explains them.
     * A verdict holds for the rendered images only
     * (counterClaimRenderedCameraImages). Deferred to a later increment: which
     * of the two explains the fails, if either.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapDeclaredOperatingConditions : IncrementGap {
    doc /*
     * The candidate's documentation declares its hands-free mode only for
     * highways and motorways with clearly marked lane lines, in fair weather
     * and visibility. It also requires speeds up to 70 mph (about 113 km/h),
     * no construction zones or roadwork, and continuous human driver
     * supervision. Supervision by a driver falls under driver monitoring,
     * which is out of scope (driverInteractionOutOfScope); the road, the
     * weather and the speed place each scenario. The scenarios with a
     * stationary or slower moving vehicle target ahead in the lane run on a
     * highway-type road in fair weather. Both stay inside these conditions.
     * The two scenarios in which no reaction is due lie outside the declared
     * conditions. A tight curve with guard pipes and a turn at a corner are no
     * highway situations. Both come from the regulation's false-reaction
     * scenarios and stay in the scope. Phase 10 reports the runs outside the
     * declared conditions apart from the runs inside them.
     *
     * At the baseline decision: the runs of SC-DRIVING-014 and SC-DRIVING-015,
     * outside the declared conditions, are reported apart from the runs of
     * SC-DRIVING-012 and SC-DRIVING-013
     * (counterClaimOutsideDeclaredConditions). Reported apart: no run of
     * SC-DRIVING-014 or SC-DRIVING-015 gives a verdict. The cases that read
     * them judge over the whole run and are inconclusive by the rule on
     * dropped images. Accepted as a known limit; the gap stays open.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }
  item gapCandidateAdmission : IncrementGap {
    doc /*
     * The governed scope holds three planned reference members. ADR 0023
     * adds S-CORE Integrated to the standalone and AAOS-integrated
     * alternatives of ADR 0014. Their common content covers:
     * - the AEBS for a vehicle target;
     * - the Autoware application and its Linux and ROS 2 runtime;
     * - the sensing baseline with LiDAR, camera, inertial measurement, and
     *   wheel odometry;
     * - the independence of the protected emergency command path;
     * - the HMI display (ADR 0026).
     *
     * The VisionPilot reference is valid but outside the planned portfolio.
     * It selects no Autoware and no LiDAR. Selecting S-CORE Integrated and
     * the display does not make the reference a planned member. The member
     * decision must address the driving application, sensing baseline and
     * common emergency brake.
     *
     * At the baseline decision: phase 3 classified the candidate and named the
     * scope decisions (memberDecisionScopeInputs). Phase 9 gave
     * DRIVING-CONFIG-002, a valid configuration that no member decision has
     * taken in. This baseline admits no member product
     * (counterClaimNoMemberProduct), and the member decision that amends ADR
     * 0014 has not been made. Deferred to a later increment.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapUpstreamContactAndRights : IncrementGap {
    doc /*
     * The upstream maintainers are not yet involved. Involve them before
     * deep adoption or vendoring, and show them a result about their project
     * before it is published. The code licence does not clear the terms of
     * the network weights or of their training data. Those terms are not yet
     * read. No upstream contact, endorsement or rights clearance is asserted.
     *
     * At the baseline decision: the upstream contact decision of 2026-11-18
     * governs outreach. Under it, the VisionPilot maintainers are shown the
     * warning-output and interface-seam draft, with the results, after the
     * phase 10 scenarios run in CARLA. At the baseline, the maintainers have
     * seen neither the results nor the draft. Nothing is posted to them before
     * the owner approves its exact text. No endorsement and no rights
     * clearance exists, and the terms of the network weights and of their data
     * are not read (counterClaimNoUpstreamEndorsementOrRights). Deferred to a
     * later increment.
     *
     * After the baseline, on 2026-11-22: DE4SDV posted a comment on pull
     * request 427 of VisionPilot, by the upstream comment decision of
     * 2026-11-22. The driving folder's upstream record (upstream.md, Upstream
     * contact) states what it reports, what it asks and what it leaves out. It
     * does not show the maintainers the draft of the warning output or the
     * interface seam. No endorsement and no rights clearance exists. Contrary
     * to the baseline paragraph, the terms of the network weights and of their
     * data were read on 2026-11-18, in a draft outside the repository. Still
     * deferred to a later increment.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item gapDriverHmiInProductLine : IncrementGap {
    doc /*
     * ADR 0026 makes the HMI display common to every planned member. On
     * 2026-11-13 the scope decision tied its realization to the member's
     * integration mode. The standalone member selects the display without an
     * AAOS SDV guest. The two integrated members select the display in the
     * AAOS SDV guest. The feature hmiDisplay remains optional outside the
     * planned portfolio. Whether the acoustic warning is common remains
     * open.
     *
     * The AEBS bench visualization is an informational display in System 2.
     * It cannot provide the System 1 collision warning. The VisionPilot
     * reference selects a guest and a display. That selection alone is not
     * evidence that the driver receives a warning.
     *
     * At the baseline decision: phase 3 classified the display and the sound
     * (driverHmiClassification). The governed scope takes in the display as
     * common content with the scope pull request of ADR 0026, outside this
     * increment. Whether the acoustic warning becomes common content of the
     * driver warning is for the member decision. Deferred to a later
     * increment.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  // The original record defines the scope labels. The S1 verdicts apply only to the tested build.
  concern vehicleTargetResponseConcern : OperationalCapabilityConcern {
    doc /*
     * vehicleTargetResponseInScope and noReactionInScope, operational part.
     * Vehicle occupants and road users need the vehicle to warn its driver
     * and brake when a forward collision is imminent. That applies to a
     * stationary or slower moving vehicle ahead in its lane. When no
     * collision is imminent, they need it to do neither. It states what they
     * expect, not how well the candidate meets it: no safety or on-road claim
     * follows from it. Answered by the operational story of phase 2.
     */
    subject;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
  }

  concern emergencyBrakingIndependenceConcern : PhysicalFunctionalMappingConcern {
    doc /*
     * vehicleTargetResponseInScope, braking part. Safety experts and
     * product-line engineers need to see which software element of the
     * candidate realizes the emergency braking. They also need to see whether
     * it is a function apart from the speed planner
     * (gapNoSeparateEmergencyFunction). The product line holds the
     * independence of the protected emergency command path as common content.
     * They need to see how its braking command keeps it. Whether the
     * candidate's braking can stand for the common capability turns on it, and
     * so does the lifecycle decision. Answered by the physical-logical mapping
     * of phase 8 for which element realizes the emergency braking. Answered by
     * the view of the claimed path in phase 8 for the independence of its
     * braking command.
     */
    subject;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder productLineEngineer : ProductLineEngineer;
  }

  concern driverWarningSequenceConcern : SystemProcessConcern {
    doc /*
     * driverWarningInScope. The driver, a vehicle occupant, needs a warning
     * of an imminent collision on the display and as a sound. Safety experts
     * need to see the sequence from the candidate's warning request to both
     * warning modes and to the start of emergency braking. They also need the
     * timing between those events, independent of the software that realizes
     * it. Phase 5 states the time of the warning before the braking as a
     * criterion. Answered by the system process of phase 6. Whether a driver
     * perceives the warning is out of scope.
     */
    subject;
    stakeholder occupant : VehicleOccupant;
    stakeholder safetyExpert : SafetyExpert;
  }

  concern scoreCommandAndWarningPathConcern : PhysicalInternalExchangeConcern {
    doc /*
     * scoreCommandPathInScope. Systems engineers and product-line engineers
     * need to see the driving command pass from the candidate through Eclipse
     * S-CORE elements to the actuation. They also need to see the warning
     * request pass through S-CORE to the AAOS SDV, with no exchange beside
     * S-CORE. They need the boundary interface by which each output leaves
     * the candidate. At the inspected revision, the candidate has neither a
     * warning output nor an S-CORE binding (gapWarningOutput,
     * gapScoreIntegration). A run that bypasses S-CORE does not judge the
     * candidate on the command path of the question. The candidate's boundary
     * stays as phase 0 draws it. The path is an internal exchange of the
     * realization holding the candidate, the S-CORE path, and the AAOS SDV.
     * Phases 6 to 8 decide that realization. Answered by the view of the
     * claimed path in phase 8.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder productLineEngineer : ProductLineEngineer;
  }

  concern vehicleTargetCriteriaConcern : RegulatoryScopeWithoutComplianceClaimConcern {
    doc /*
     * vehicleTargetCriteriaInScope. Compliance engineers and verification
     * engineers need each criterion for a vehicle target traced to UNECE
     * R152; simulation makes no statement about compliance or type approval.
     * They need the provision it derives from (gapVehicleTargetCriteria), the
     * product-line requirement it judges, whose obligation it is, and what
     * simulation cannot show. A criterion met in simulation holds for the
     * simulated configuration
     * only (asmSimulatedConfigurationStandsIn). Answered by the requirement
     * definition table of phase 5.
     */
    subject;
    stakeholder complianceEngineer : ComplianceEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  concern candidateVerdictConcern : ArgumentationAssuranceConcern {
    doc /*
     * verdictEvidenceInScope. Product-line engineers and verification
     * engineers need the lifecycle decision to rest on a pass or fail for each
     * requirement and scenario. Each verdict must bind to the candidate
     * revision that ran and to the simulated configuration. A build with a
     * change that upstream has not merged is a different candidate, and its
     * verdicts are reported apart (gapCandidateBehaviorUnverified). A fail
     * stays a recorded result. A fail that a mismatch of the simulated camera
     * image or of the camera calibration may explain stays a fail, and names
     * gapCameraImageAndGeometry. Answered by the argumentation assurance view
     * of phase 10.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
  }
}
