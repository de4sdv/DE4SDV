/*
 * Shared driver-assistance boundary for VisionPilot, its concerns and its
 * link to the visionPilot feature. Sources:
 * baseline/pre-mbple-consolidation-2026-12 and
 * configuration-management/baselines/bl-driving-002-p11.md.
 * This boundary defines no implementation and supplies no runtime result.
 * S1 applies only to the modified build and simulated configuration that
 * ran. It implies no product-line admission and makes no compliance claim.
 */
package DE4SDV_DriverAssistanceSystem {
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
     * The candidate is a proposed application system, not a member product.
     */
  }
  part candidateDriverAssistanceSystem : DriverAssistanceSystem;
  // The candidate requires visionPilot. Selection does not imply admission.
  dependency assistanceSystemOnVisionPilotFeature
    from candidateDriverAssistanceSystem
    to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack::visionPilot;

  item asmBenchReuse : IncrementAssumption {
    doc /*
     * The S-CORE command path, actuation adapter and warning path to the
     * AAOS SDV display can carry a second application. Their results for
     * the first application are not evidence for this one. The original
     * state display had no delivery deadline. Its operation does not
     * establish timely delivery of a collision warning.
     */
  }
  item gapVehicleTargetCriteria : IncrementGap {
    doc /*
     * The candidate's vehicle-target criteria trace to their source and
     * identify the responsible system
     * (vehicleTargetCriteriaFixedInPhase5). The cases use those criteria.
     * The two false-reaction scenarios use guidance, not a prescribed
     * test.
     *
     * The common AEBS still lacks quantified obligations for detection,
     * warning timing and modality, braking demand and non-activation for a
     * vehicle target. Simulation cannot establish observability or
     * compliance on a real vehicle.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapNoSeparateEmergencyFunction : IncrementGap {
    doc /*
     * The candidate derives its warning and emergency braking from the
     * speed planner's acceleration. It sends one driving command. It has
     * no independent protected emergency command path
     * (counterClaimNoIndependentEmergencyPath). Whether this braking can
     * serve the common capability remains open.
     *
     * In the five judged S1 runs of SC-DRIVING-012 the candidate commanded
     * no deceleration stronger than 0.46 m/s² before contact.
     * S1 records a fail for VC-DRIVING-036 and VC-DRIVING-037. It records
     * a fail for VC-DRIVING-042 because no warning request started. Dropped
     * images make VC-DRIVING-041 inconclusive.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapWarningOutput : IncrementGap {
    doc /*
     * At the inspected revision the vehicle interface carries steering and
     * acceleration but no warning. The application's own visualization and
     * log cannot warn the driver through AAOS SDV. The modified build adds
     * a hand-off (phase8WarningOutputPlaced). The upstream revision lacks
     * this output.
     *
     * S1 records a fail for VC-DRIVING-042. Dropped images left VC-DRIVING-040 and
     * VC-DRIVING-043 inconclusive. The interface change alone does not
     * demonstrate a warning.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapCandidateBehaviorUnverified : IncrementGap {
    doc /*
     * S1 covers the modified build only. Its verdicts apply to VisionPilot
     * 014e0e7a with the DE4SDV S-CORE interface and visualization recorder
     * (counterClaimBuildWithUnmergedChanges). The inspected revision
     * without them has run on no DE4SDV bench. A different build needs its
     * own evidence.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }
  item gapScoreIntegration : IncrementGap {
    doc /*
     * The modified application runs under the Eclipse S-CORE Launch
     * Manager. The DE4SDV interface carries its driving command and
     * warning request at the process boundary
     * (phase8ScoreIntegrationPlaced). The inspected upstream revision
     * lacks this binding.
     *
     * VC-DRIVING-038 and VC-DRIVING-043 remain inconclusive. The separate
     * S-CORE path stop run tests the stop clause of VC-DRIVING-038. Its
     * judged window contains 32 dropped images from 2855.010 s to
     * 2897.010 s of simulation time. The stop at about 2870.36 s leaves
     * 26.65 s of ticks after it. GAP-DRIVING-014 records the bench
     * limitations.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapCameraImageAndGeometry : IncrementGap {
    doc /*
     * The network's training images differ from the rendered images.
     * Distance estimation depends on calibration. S1 does not identify
     * whether detection range or calibration explains the failures of
     * VC-DRIVING-036, VC-DRIVING-037 and VC-DRIVING-042. A possible
     * mismatch does not overturn a failure. The verdicts cover rendered
     * images only (counterClaimRenderedCameraImages).
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapDeclaredOperatingConditions : IncrementGap {
    doc /*
     * The candidate's documentation declares its hands-free mode only for
     * highways and motorways with clearly marked lane lines, in fair weather
     * and visibility. It also requires speeds up to 70 mph (about 113 km/h),
     * no construction zones or roadwork, and continuous human driver
     * supervision. Classify the scenarios by road, weather and speed
     * only. SC-DRIVING-012 and SC-DRIVING-013 use highway-type roads in
     * fair weather within those limits. The tight curve with guard pipes
     * and the turn at a corner in SC-DRIVING-014 and SC-DRIVING-015 lie
     * outside them. Report the two groups separately. The tests do not
     * establish human supervision or assess driver monitoring. Dropped
     * images leave both whole-run assessments outside the declared
     * conditions inconclusive (counterClaimOutsideDeclaredConditions).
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
     * DRIVING-CONFIG-002 has no admission (counterClaimNoMemberProduct).
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapUpstreamContactAndRights : IncrementGap {
    doc /*
     * No upstream endorsement or rights clearance exists. The code licence
     * does not clear the network weights or their training data. The
     * repository holds no review of those terms. The upstream record in
     * features/driving/upstream.md documents the contact, not permission
     * to adopt or distribute the candidate
     * (counterClaimNoUpstreamEndorsementOrRights).
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item gapDriverHmiInProductLine : IncrementGap {
    doc /*
     * ADR 0026 makes the HMI display common to every planned member. Its
     * realization depends on the member's integration mode. The standalone
     * member selects the display without an AAOS SDV guest. The two
     * integrated members select the display in the AAOS SDV guest. The
     * feature hmiDisplay remains optional outside the planned portfolio.
     * Whether the acoustic warning is common remains open.
     *
     * The AEBS bench visualization is an informational display in System 2.
     * It cannot provide the System 1 collision warning. The VisionPilot
     * reference selects a guest and a display. That selection alone is not
     * evidence that the driver receives a warning.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  concern vehicleTargetResponseConcern : OperationalCapabilityConcern {
    doc /*
     * Vehicle occupants and road users need the vehicle to warn its driver
     * and brake when a forward collision is imminent. That applies to a
     * stationary or slower moving vehicle ahead in its lane. When no
     * collision is imminent, they need it to do neither. It states what they
     * expect, not how well the candidate meets it: no safety or on-road claim
     * follows from it.
     */
    subject;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
  }

  concern emergencyBrakingIndependenceConcern : PhysicalFunctionalMappingConcern {
    doc /*
     * Safety experts and product-line engineers need to see which software
     * element of the candidate realizes the emergency braking. They also
     * need to see whether it is a function apart from the speed planner
     * (gapNoSeparateEmergencyFunction). The product line holds the
     * independence of the protected emergency command path as common
     * content. They need to see how its braking command keeps it. Whether
     * the candidate can provide the common capability remains open.
     */
    subject;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder productLineEngineer : ProductLineEngineer;
  }

  concern driverWarningSequenceConcern : SystemProcessConcern {
    doc /*
     * The driver, a vehicle occupant, needs a warning
     * of an imminent collision on the display and as a sound. Safety experts
     * need to see the sequence from the candidate's warning request to both
     * warning modes and to the start of emergency braking. They also need the
     * timing between those events, independent of the software that realizes
     * it. The warning lead time is measured relative to the start of
     * emergency braking. Warning delivery does not establish that the
     * driver perceived the warning.
     */
    subject;
    stakeholder occupant : VehicleOccupant;
    stakeholder safetyExpert : SafetyExpert;
  }

  concern scoreCommandAndWarningPathConcern : PhysicalInternalExchangeConcern {
    doc /*
     * Systems engineers and product-line engineers
     * need to see the driving command pass from the candidate through Eclipse
     * S-CORE elements to the actuation. They also need to see the warning
     * request pass through S-CORE to the AAOS SDV, with no exchange beside
     * S-CORE. They need the boundary interface by which each output leaves
     * the candidate. At the inspected revision, the candidate has neither a
     * warning output nor an S-CORE binding (gapWarningOutput,
     * gapScoreIntegration). A run that bypasses S-CORE does not judge the
     * candidate on that command path. The path is an internal exchange of
     * the realization holding the candidate, the S-CORE path and the AAOS
     * SDV.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder productLineEngineer : ProductLineEngineer;
  }

  concern vehicleTargetCriteriaConcern : RegulatoryScopeWithoutComplianceClaimConcern {
    doc /*
     * Compliance engineers and verification
     * engineers need each criterion for a vehicle target traced to UNECE
     * R152; simulation makes no statement about compliance or type approval.
     * They need the provision it derives from (gapVehicleTargetCriteria), the
     * product-line requirement it judges, whose obligation it is, and what
     * simulation cannot show. A criterion met in simulation holds for the
     * simulated configuration only.
     */
    subject;
    stakeholder complianceEngineer : ComplianceEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  concern candidateVerdictConcern : ArgumentationAssuranceConcern {
    doc /*
     * Product-line engineers and verification engineers need a verdict for
     * each requirement and scenario, including an explicit inconclusive
     * result when evidence is insufficient. Each verdict must bind to the
     * candidate revision that ran and to the simulated configuration. A
     * build with a change that upstream has not merged is a different
     * candidate, and its verdicts are reported apart
     * (gapCandidateBehaviorUnverified). A fail stays a recorded result. A
     * fail that a mismatch of the simulated camera image or of the camera
     * calibration may explain stays a fail, and names
     * gapCameraImageAndGeometry.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
  }
}
