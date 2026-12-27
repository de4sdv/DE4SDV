/*
 * Shared closed-loop driving boundary for the AutoE2E candidate.
 * Source: baseline/pre-mbple-consolidation-2026-12,
 * configuration-management/baselines/bl-driving-001-p11.md.
 * The baseline accepts no runtime evidence. The candidate is not an
 * admitted product. Verification owns the limits of the cloud bench.
 */
package DE4SDV_ClosedLoopDrivingSystem {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;

  part def ClosedLoopDrivingSystem {
    doc /*
     * Candidate System 1 driving-function boundary: camera/ego-state input,
     * learned planning, command execution and operational-state publication.
     * This is a proposed application/control system, not a new vehicle product
     * line or an admitted member of the existing AEBS product line.
     */
  }
  part candidateDrivingSystem : ClosedLoopDrivingSystem;

  item asmEngineeringUse : IncrementAssumption {
    doc /*
     * The candidate driving function belongs to System 1; the simulator,
     * cloud bench and evidence instruments belong to System 2. The first
     * intended use is controlled software-in-the-loop engineering. It is
     * production-oriented in functional causality, not production-ready.
     */
  }
  item asmSourceAuthenticity : IncrementAssumption {
    doc /*
     * A pinned checkpoint and its compatible input geometry/history are the
     * inference source. Actual predictions, commands and observation data
     * are retained. Random weights, synthetic-input speed results, repeated
     * camera histories and CARLA autopilot are not substitutes for that
     * source. The history carries one bounded deviation. Under that
     * deviation, the checkpoint gets the ego-motion history with its yaw
     * rate and curvature as zero. Its own yaw history, fed back in the
     * closed loop, turned its plans off the lane. GAP-DRIVING-010 records
     * the deviation and the trigger to revisit it.
     */
  }
  item asmCandidateReuse : IncrementAssumption {
    doc /*
     * The existing S-CORE and AAOS SDV integration is a reuse candidate,
     * not trajectory transport evidence and not safety evidence. Reuse must
     * preserve its Linux/Android execution-domain separation and explicit
     * unqualified integration assumptions. Its AEBS claims remain unchanged.
     */
  }

  item gapClosedLoopPerformance : IncrementGap {
    doc /*
     * The bench measures planning period and margin (GAP-DRIVING-013).
     * Rendering and capture performance remain unmeasured against the
     * objectives of 20 fresh rendered frames per wall-clock second and 24
     * fps capture without retiming. Neither objective is a requirement or
     * a verified rate. Neither implies 24 predictions per second.
     *
     * Report inference cadence, simulation real-time factor,
     * input-to-actuation age and AAOS observation age separately.
     * Trajectory sample spacing is not model invocation rate. Bench timing
     * does not establish real-time operation on target hardware
     * (counterClaimNoRealTimeOnTarget).
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }
  item gapModelInputAndFeedback : IncrementGap {
    doc /*
     * Camera calibration, coordinate frames, time alignment and history
     * priming must match the checkpoint. Ego-motion history is read
     * through the bounded deviation of asmSourceAuthenticity
     * (GAP-DRIVING-010). The adapter converts acceleration/curvature
     * samples into controls. They are not steering commands or world
     * waypoints.
     *
     * The simulator and checkpoint conversions ran in the closed loop
     * (phase8ConversionPlacement). Correcting the control and actuation
     * conversion errors does not establish stability.
     * The recorded runs show no turn from the route (GAP-DRIVING-011) and
     * no lane keeping (GAP-DRIVING-012). CARLA imagery introduces domain
     * shift. The degraded-input cases cover only the injected faults
     * (counterClaimBoundedFaults).
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }
  item gapTransportAndControl : IncrementGap {
    doc /*
     * The S-CORE path carries plans and control commands. AAOS observes
     * plan, state and health outside the fast control loop. The existing
     * AEBS path does not supply evidence for this integration. The IVI
     * observer received the typed data in two runs (GAP-DRIVING-006).
     *
     * REQ-DRIVING-020 to REQ-DRIVING-029 define the stop response. No
     * recorded run has judged transport without bypass (VC-DRIVING-014),
     * stopping on lost commands (VC-DRIVING-028), or independence of
     * planning from observation (VC-DRIVING-018 and VC-DRIVING-019).
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapProductLineAdmission : IncrementGap {
    doc /*
     * ADR 0014 governs admission. ADR 0023 adds an Autoware member with
     * S-CORE Integrated, not the AutoE2E reference. The reference selects
     * AutoE2E instead of Autoware and no LiDAR. A member decision must
     * address both differences and identify the runtime for the common
     * Vehicle-Target AEBS. It must preserve the independence of the
     * protected emergency command path. Simulator or cloud selection must
     * not become a vehicle feature.
     *
     * DRIVING-CONFIG-001 is valid but not admitted (counterClaimNoMembership).
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapAdoptionAndRights : IncrementGap {
    doc /*
     * Involve upstream maintainers before deep adoption or vendoring. Pin
     * the source, checkpoint and compatible configuration separately. The
     * code license does not clear the checkpoint or training data for
     * distribution or public evidence. Adoption approval and checkpoint
     * rights remain unresolved (counterClaimCheckpointRightsAndTransfer).
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  concern drivenAlongTheRouteConcern : OperationalCapabilityConcern {
    doc /*
     * Vehicle occupants need the vehicle to take them along the route
     * to the destination the driver chose on navigation. The driving
     * system's own plans steer and
     * accelerate the vehicle along that route. It states what the occupants
     * expect, not how well the vehicle drives: no driving-quality, safety or
     * on-road claim follows from it.
     */
    subject;
    stakeholder occupant : VehicleOccupant;
  }

  concern checkpointCommandAuthorityConcern : PhysicalFunctionalMappingConcern {
    doc /*
     * Systems engineers, verification engineers, and
     * open-source reviewers need to see that the pinned AutoE2E checkpoint's
     * planning output determines steering and acceleration in CARLA. They
     * need to see no autopilot, replay, or other source of commands in
     * between.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern scoreCommandPathConcern : PhysicalInternalExchangeConcern {
    doc /*
     * System architects,
     * software developers, and maintainers need to see plan and command items
     * pass through Eclipse S-CORE elements between planner and actuation.
     * They need to see that those items do not pass beside S-CORE elements.
     * An exchange that skips S-CORE means S-CORE is not on the path.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder softwareDeveloper : SoftwareDeveloper;
    stakeholder maintainer : Maintainer;
  }

  concern aaosObservationFidelityConcern : PhysicalContextExchangeConcern {
    doc /*
     * The driver, a vehicle
     * occupant, needs the plan, vehicle state and health shown on AAOS SDV
     * to be those of the running loop. Verification engineers and
     * open-source reviewers need to see which items cross to AAOS SDV Core,
     * Gateway, and IVI, and from which producer. A mock or replayed stream
     * does not count. This concern is typed for AAOS as a context role of the
     * driving system.
     */
    subject;
    stakeholder occupant : VehicleOccupant;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern degradedInputBehaviorConcern : FunctionalBehaviorConcern {
    doc /*
     * Vehicle occupants and road
     * users need the vehicle to stop or the function to disable in a defined
     * way. That response applies when camera input, ego state, the route, or
     * the plan becomes invalid, lost, or stale. In those cases, they need
     * that response instead of acting on the last plan. Safety experts and
     * system architects need to see which function detects that condition and
     * how old an input may be. They also need to see how the vehicle stops or
     * the function disables, independent of the software that implements it.
     * No safety claim follows from it.
     */
    subject;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder systemArchitect : SystemArchitect;
  }

  concern timeDomainHonestyConcern : ArgumentationAssuranceConcern {
    doc /*
     * Verification engineers and
     * systems engineers need each timing claim to name its time domain.
     * Simulation time, rendered frames, inference cadence, transport latency,
     * input-to-actuation age, and wall clock are measured separately. That
     * separation keeps any real-time claim from resting on a single number or
     * on another domain's measurement.
     */
    subject;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  concern reproducibleClosedLoopEvidenceConcern : ArgumentationAssuranceConcern {
    doc /*
     * Verification engineers, maintainers, and
     * open-source reviewers need closed-loop claims tied to evidence another
     * engineer can rerun. That evidence includes pinned scenarios,
     * configuration, checkpoint, per-hop logs, and the actual capture. Every
     * failed or missing run stays recorded as a gap rather than dropped.
     */
    subject;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder maintainer : Maintainer;
    stakeholder reviewer : OpenSourceReviewer;
  }
}
