/*
 * Highway ODD monitor for the camera-only VisionPilot candidate. Sources:
 * baseline/pre-mbple-consolidation-2026-12 and
 * configuration-management/baselines/bl-odd-001-p11.md.
 * This boundary supplies no runtime result and makes no on-road, safety,
 * SOTIF, compliance or product-line admission claim.
 */
package DE4SDV_ODDMonitoringSystem {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_DriverAssistanceSystem::candidateDriverAssistanceSystem;
  private import DE4SDV_DriverAssistanceSystem::gapDeclaredOperatingConditions;
  private import SAF_Viewpoints::*;

  part def ODDComplianceMonitorSystem {
    doc /*
     * Candidate System 1 boundary for a European divided multi-lane highway
     * corridor. The corridor has right-hand traffic, at least two lanes per
     * direction, clear lane markings, no junctions, no vulnerable road users
     * and a geofenced authorized zone.
     *
     * In: timestamped Current Operational Domain (COD) observations of the
     * roadway class, lane markings, authorized zone, precipitation, visibility
     * range, ambient illumination and ego speed. The monitor also receives
     * perception input health, sample freshness metadata and activation
     * requests for driver assistance.
     *
     * Inside: the monitor checks the COD against the restrictive Operational
     * Design Domain (ODD) and supervises input freshness. It tracks compliance
     * (inODD, boundaryWarning, outOfODD, unknownFailClosed) with recovery
     * hysteresis. It gates engagement before activation and triggers a
     * bounded fallback on exit during operation.
     *
     * Out: an engagement enable or inhibition gate, a fallback or disengagement
     * trigger, and the ODD state with the exit cause for driver notification.
     * The driver-assistance application, sensing, localization, actuation,
     * Eclipse S-CORE transport, AAOS SDV guest and protected AEBS path stay
     * outside the monitor. The monitor neither commands emergency braking
     * nor replaces the collision warning.
     */
  }
  part oddComplianceMonitorSystem : ODDComplianceMonitorSystem;

  // The candidate requires VisionPilot. Its presence does not admit a product.
  dependency oddComplianceMonitorSystemOnVisionPilotFeature
    from oddComplianceMonitorSystem
    to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack::visionPilot;

  item asmODDBuildsOnDrivingBaseline : IncrementAssumption {
    doc /*
     * The monitor uses the camera-only assistance candidate, its Eclipse
     * S-CORE path and its AAOS SDV warning boundary as the integration
     * context. Evidence for the driving application does not establish
     * monitor behavior.
     */
  }
  dependency oddMonitoringUsesAssistanceCandidate
    from asmODDBuildsOnDrivingBaseline to candidateDriverAssistanceSystem;
  dependency oddMonitoringAddressesDeclaredConditionsGap
    from oddComplianceMonitorSystem to gapDeclaredOperatingConditions;

  item asmODDDeclaredBoundsSufficient : IncrementAssumption {
    doc /*
     * This configuration uses roadway class, lane-marking state, operational
     * zone status, precipitation, visibility range, ambient illumination and
     * ego speed. These inputs suffice for deterministic evaluation only if
     * the monitor checks perception health and sample freshness and fails
     * closed on unknown conditions. These attributes do not define every
     * highway operating environment.
     */
  }

  item gapODDObservabilityOracleVsOnboard : IncrementGap {
    doc /*
     * The monitor separates onboard speed and perception inputs (mw::com
     * 7421) from external CARLA telemetry (mw::com 7422). In simulation,
     * a world or map-zone feed can supply precipitation, visibility range,
     * illumination, roadway class and zone status. Those inputs do not
     * demonstrate onboard weather perception.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }

  item gapODDProductLineAdmissionOpen : IncrementGap {
    doc /*
     * The camera-only candidate does not establish ODD variability across
     * members, ML OOD or OMS monitoring, lateral Minimal Risk Maneuver
     * control or sensor calibration. Neither ODD-CONFIG-001 nor runtime ODD
     * monitoring enters the governed product line without a separate scope
     * decision under ADR 0014.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  concern oddHighwayAvailabilityConcern : OperationalCapabilityConcern {
    doc /*
     * Vehicle occupants and road users need automated highway driving
     * assistance to engage only inside its declared highway corridor and
     * operating conditions. They need predictable withdrawal when conditions
     * leave that envelope or observations stop. The occupant needs to know why.
     */
    subject;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
  }

  concern oddOperationalStateConcern : OperationalStateConcern {
    doc /*
     * Systems engineers and safety experts need to see which operational
     * states govern highway operation across roadway, lane markings, zone,
     * weather, visibility, illumination and speed. Which states permit
     * engagement, nominal assistance or bounded exit? Which transitions
     * follow a change in conditions, and which observations come from
     * outside the vehicle?
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder safetyExpert : SafetyExpert;
  }

  concern oddFailClosedMonitorStateConcern : SystemStateConcern {
    doc /*
     * Safety experts and systems engineers need to distinguish nominal
     * compliance, boundary warning, exit and unknown fail-closed states.
     * How do those states govern engagement, the response to stale inputs,
     * fallback and recovery hysteresis?
     * How does the monitor distinguish startup warm-up from perception
     * loss during operation?
     */
    subject;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  concern oddBoundaryObservationExchangeConcern : SystemContextExchangeConcern {
    doc /*
     * Systems engineers and safety experts need to see who supplies
     * observations, health metadata and activation requests. Who receives
     * the gate, fallback trigger and driver notification? They need to
     * distinguish onboard observations from external world feeds and exit
     * notifications from collision warnings.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder safetyExpert : SafetyExpert;
  }

  concern oddMonitorRealizationStructureConcern : PhysicalStructureConcern {
    doc /*
     * System architects and product-line engineers need to see which
     * physical and software elements realize the monitor in the assistance
     * configuration. Which element loads the projected ruleset? The
     * projection scripts and the simulation environment belong to System 2,
     * not to this System 1 structure.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder productLineEngineer : ProductLineEngineer;
  }

  concern oddScoreMonitorAndNotificationPathConcern : PhysicalInternalExchangeConcern {
    doc /*
     * System architects and systems engineers need to trace COD observations,
     * engagement gates and fallback triggers over Eclipse S-CORE. How do the
     * ODD state, inhibition reason and exit cause reach the AAOS SDV guest
     * without changing the protected AEBS path or its collision warning?
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  concern oddVerdictAndProjectionAssuranceConcern : ArgumentationAssuranceConcern {
    doc /*
     * Product-line engineers and verification engineers need a measured
     * verdict per requirement for in-ODD operation, inhibition, exit, sensor
     * loss and recovery. Each verdict needs the projected ASAM OpenODD
     * artifact, ruleset, scenario table, simulator build and commit revision.
     * How can they reproduce the projection without a hand-edited copy,
     * distinguish startup image loss from loss in operation, and retain
     * failures? Results apply only to the simulated Town06_Opt configuration.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
  }
}
