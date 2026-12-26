/*
 * Shared closed-loop driving boundary for the AutoE2E candidate.
 * Refactor equivalence: baseline/pre-mbple-consolidation-2026-12,
 * configuration-management/baselines/bl-driving-001-p11.md.
 * Scope labels cite the original INC-DRIVING-001 record. The baseline
 * accepts no runtime evidence. The assumptions and gap dispositions remain
 * with the driving function. This move admits no product.
 */
package DE4SDV_ClosedLoopDrivingFraming {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;

  part def ClosedLoopDrivingSystem {
    doc /*
     * Candidate System 1 driving-function boundary: camera/ego-state input,
     * learned planning, command execution and operational-state publication.
     * This is a proposed application/control system, not a new vehicle product
     * line or an admitted member of the existing AEBS product line. Detailed
     * actors, interfaces and product-line classification follow in phases 2/3.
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
     * camera histories and CARLA autopilot are not substitutes for that source.
     * The history carries one bounded deviation (owner decision of
     * 2026-11-09). Under that deviation, the checkpoint gets the ego-motion
     * history with its yaw rate and curvature as zero. Its own yaw history,
     * fed back in the closed loop, turned its plans off the lane.
     * GAP-DRIVING-010 records the deviation and the trigger to revisit it.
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
     * Performance is unmeasured on the combined bench. Planning objectives
     * are at least 20 fresh rendered frames per wall-clock second and a
     * 24 fps live-capture target, without retiming a slow simulation. They
     * do not require or prove 24 new predictions per second. Rendering and
     * capture rates, inference cadence, simulation real-time factor,
     * input-to-actuation age and AAOS observation age need separate evidence.
     * Trajectory sample spacing is not model invocation rate. Phase 5 must
     * fix scenario, resolution, duration, measurement windows, drop tolerance,
     * control deadlines and freshness limits before the readiness probe.
     * Poor checkpoint performance is an early hold/redirect condition, not
     * a reason to replace closed-loop actuation with a prediction overlay.
     *
     * At the baseline decision: the planning period is measured on the bench
     * host, and GAP-DRIVING-013 states the runs and their margin. The
     * rendered frame rate and the capture rate of the simulator are not
     * judged. No requirement and no verification case carries the 20 rendered
     * frames per second or the 24 fps capture target. Nothing measured is
     * real-time operation on target hardware or a performance promise
     * (counterClaimNoRealTimeOnTarget). Accepted as a known limit; the gap
     * stays open.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }
  item gapModelInputAndFeedback : IncrementGap {
    doc /*
     * A CARLA adapter is not yet realized. Camera calibration, coordinate
     * frames, image and ego-motion history, time alignment, and history priming
     * must match the selected checkpoint. The ego-motion history is read
     * through the bounded deviation of asmSourceAuthenticity. Output
     * acceleration/curvature samples are not already CARLA steering commands
     * or world waypoints.
     * Control conversion and feedback need verification. CARLA imagery
     * introduces domain shift; interface compatibility alone cannot establish
     * useful driving, stability or collision outcomes.
     *
     * At the baseline decision: the conversions between the simulator and the
     * checkpoint are realized where phase 8 placed them
     * (phase8ConversionPlacement). Those conversions ran in the closed loop.
     * The runs found two errors of the bench, one in the control conversion
     * and one in the actuation conversion, and both were corrected
     * (GAP-DRIVING-012). What this gap warned of holds. With matching
     * interfaces, the pinned checkpoint needs the bounded deviation of its
     * motion history (GAP-DRIVING-010). With matching interfaces, it also
     * takes no turn from the route (GAP-DRIVING-011) and keeps no lane
     * (GAP-DRIVING-012). The degraded-input cases cover the faults they
     * inject and no other (counterClaimBoundedFaults). Accepted as a known
     * limit; the gap stays open.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }
  item gapTransportAndControl : IncrementGap {
    doc /*
     * No AutoE2E planning/control contract or AAOS trajectory consumer exists
     * in the existing AEBS path. Later architecture must realize S-CORE on
     * the functional path and avoid a direct planner-to-CARLA bypass. AAOS
     * consumes genuine plan/state/health; its display is not in the fast
     * control loop. Invalid, late, lost or stale plans need a defined
     * stop/disable response in simulation and retained fault-path evidence.
     *
     * At the baseline decision: the design this gap asks for exists. S-CORE
     * is on the functional path (phase8TransportSettled). The observer on the
     * IVI VM consumed the typed plan, vehicle state, and health in two runs
     * (GAP-DRIVING-006). REQ-DRIVING-020 to REQ-DRIVING-029 define the stop
     * response. The evidence it asks for is incomplete. No recorded run has
     * judged that plans and commands pass over S-CORE (VC-DRIVING-014). No
     * recorded run has judged the stop on lost commands (VC-DRIVING-028). Nor
     * has any recorded run judged that planning is independent of the
     * observation (VC-DRIVING-018 and VC-DRIVING-019). Deferred to a later
     * increment with those runs.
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
     * At the baseline decision: phase 3 classified the capability and named
     * the owner scope decisions (memberDecisionScopeInputs). Phase 9 gave
     * DRIVING-CONFIG-001, a valid configuration that is not admitted. The
     * member decision that amends ADR 0014 has not been made, and this
     * baseline admits no member product (counterClaimNoMembership). Deferred
     * to a later increment.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapAdoptionAndRights : IncrementGap {
    doc /*
     * Involve the upstream maintainers before deep adoption or vendoring.
     * Pin source, checkpoint and compatible configuration separately and
     * resolve checkpoint/data terms before distribution or public evidence.
     * An open-source code license is not checkpoint-use clearance. No
     * upstream contact, adoption approval or rights clearance is asserted.
     *
     * At the baseline decision: DE4SDV posted in the upstream repositories on
     * 2026-11-11 (upstream.md of this folder, Upstream contact). No adoption
     * approval and no rights clearance exists, and the checkpoint's terms
     * stay unresolved (counterClaimCheckpointRightsAndTransfer). Deferred to
     * a later increment.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapBoundedCloudCampaign : IncrementGap {
    doc /*
     * GPU and KVM host topology is a System 2 candidate, not a selected
     * product deployment. Before a paid run, obtain campaign authorization,
     * check actual capacity, storage and regional cost, refresh credit and
     * enforce a bounded shutdown with evidence exported first. Quota is not
     * spend authorization and budget alerts are not a shutdown mechanism.
     * This framing starts no compute resources and grants no paid-run approval.
     *
     * At the baseline decision: the owner authorized the campaign and its
     * runs were made. The owner ended the runs of this increment on
     * 2026-11-11 and keeps the remaining allowance for a later increment; the
     * machines are stopped, not deleted. Deferred with that allowance: a
     * further paid run needs the same conditions.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  // Scope labels trace the original questions. ADAS/AD owns the stakeholder concerns.
  concern drivenAlongTheRouteConcern : OperationalCapabilityConcern {
    doc /*
     * learnedDrivingInScope, operational part. Vehicle occupants need the
     * vehicle to take them along the route to the destination the driver
     * chose on navigation. The driving system's own plans steer and
     * accelerate the vehicle along that route. It states what the occupants
     * expect, not how well the vehicle drives: no driving-quality, safety or
     * on-road claim follows from it. Answered by the operational story of
     * phase 2.
     */
    subject;
    stakeholder occupant : VehicleOccupant;
  }

  concern checkpointCommandAuthorityConcern : PhysicalFunctionalMappingConcern {
    doc /*
     * learnedDrivingInScope. Systems engineers, verification engineers, and
     * open-source reviewers need to see that the pinned AutoE2E checkpoint's
     * planning output determines steering and acceleration in CARLA. They
     * need to see no autopilot, replay, or other source of commands in
     * between. Answered by the physical-functional mapping of phase 8.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern scoreCommandPathConcern : PhysicalInternalExchangeConcern {
    doc /*
     * integrationAndObservationInScope, S-CORE part. System architects,
     * software developers, and maintainers need to see plan and command items
     * pass through Eclipse S-CORE elements between planner and actuation.
     * They need to see that those items do not pass beside S-CORE elements.
     * An exchange that skips S-CORE means S-CORE is not on the path. Answered
     * by the physical internal exchanges of phase 8.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder softwareDeveloper : SoftwareDeveloper;
    stakeholder maintainer : Maintainer;
  }

  concern aaosObservationFidelityConcern : PhysicalContextExchangeConcern {
    doc /*
     * integrationAndObservationInScope, AAOS part. The driver, a vehicle
     * occupant, needs the plan, vehicle state and health shown on AAOS SDV
     * to be those of the running loop. Verification engineers and
     * open-source reviewers need to see which items cross to AAOS SDV Core,
     * Gateway, and IVI, and from which producer. A mock or replayed stream
     * does not count. This concern is typed for AAOS as a context role of the
     * driving system. If phase 2 places AAOS inside the boundary, the
     * question becomes a physical internal exchange.
     */
    subject;
    stakeholder occupant : VehicleOccupant;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern degradedInputBehaviorConcern : FunctionalBehaviorConcern {
    doc /*
     * feedbackAndTimingInScope, behavior part. Vehicle occupants and road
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
     * feedbackAndTimingInScope, timing part. Verification engineers and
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
     * closedLoopEvidenceInScope. Verification engineers, maintainers, and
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
