/*
 * DE4SDV E/E architecture: Phase 0 framing, the Phase 1 concerns and the
 * baseline decision of Phase 11. One increment spans framing, realization,
 * verification on a virtual vehicle and the baseline decision. The framing
 * asserts no implementation, no runtime result, no product-line admission and
 * no compliance.
 */
package DE4SDV_EEArchitectureFraming {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_RequirementsKernel::*;
  private import DE4SDV_IncrementWorkflow::IncrementCharter;
  private import DE4SDV_MethodProcess::*;
  private import DE4SDV_MethodViewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import Views::*;

  occurrence def EEArchitectureIncrement :> EngineeringIncrement;

  occurrence <'INC-EE-001'> eeArchitectureIncrement : EEArchitectureIncrement {
    doc /*
     * This owner-requested increment addresses a first part of the product
     * line's electrical/electronic (E/E) architecture. That part is the
     * vehicle network between the central computer and an actuation ECU on
     * CAN. On 2026-11-17, the owner decided to start this increment and to
     * frame it now. On 2026-11-18, the owner decided to carry out Phases 1
     * to 3 before the baseline of the driver-assistance increment,
     * INC-DRIVING-002. This increment carries the driving command of
     * INC-DRIVING-002. After that baseline, the owner decided on 2026-11-21
     * to start Phase 4. The testbed with its readiness probe waits for a
     * further decision of the owner. This framing changes neither the
     * platform stack, the governed product-line scope nor another increment.
     * All phases retain this identity. This package holds Phase 0 and the
     * Phase 1 concerns.
     */
  }

  requirement eeArchitectureProblem : ProblemStatement {
    subject eeArchitectureSubject : EEArchitectureIncrement;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    doc /*
     * The model describes one SoC as the compute of a member product and
     * names the vehicle network only as a boundary. The platform stack
     * describes one SoC with a main side and an optional guest side. It
     * keeps its hardware layer abstract; that layer names SoC, MCU, sensors
     * and actuators. The boundary model of the AAOS SDV middleware gives the
     * vehicle network two Ethernet ports. Its text names a VLAN-capable
     * switch, an optional DMZ, a telematics control unit and legacy ECUs.
     * However, it models none of them, nor any zone, bus or route. The
     * hand-off from the vehicle interface to the brake ECU is a recorded
     * open obligation of the AEBS realization. In the benches, the actuation
     * is a simulator or a simulator client on a bench host, not an ECU. In
     * the driving benches, it is an actuation adapter on the host that runs
     * Eclipse S-CORE. Nothing in the model says how a command reaches an
     * actuator across a vehicle network, or what happens when that network
     * fails.
     */
  }

  item eeArchitectureQuestion : IncrementEngineeringQuestion {
    doc /*
     * Suppose the actuation is an ECU on a CAN bus at the edge of a zonal
     * vehicle network. In that setting, does the path of the driving command
     * keep the properties the model asks of command paths in earlier
     * increments? This question applies across that network on two routes.
     * One route goes through the Ethernet backbone and a zone controller;
     * the other goes over a direct link from the central computer. The model
     * asks three properties in earlier increments. First, the actuation can
     * detect command loss, delay, repetition or corruption, which
     * REQ-DRIVING-039 asks on the Eclipse S-CORE path. Second, a stop
     * response follows when no valid command has reached the actuation for
     * 200 ms of simulation time. REQ-DRIVING-028 asks that property of the
     * closed-loop driving system. Third, no uncontrolled emergency
     * intervention command comes from a failure of the non-safety middleware
     * integration path. REQ-MW-006 asks that property of each member
     * product. For the driving command, the driver-assistance increment
     * places a share of that requirement at the actuation: to apply no
     * command that the actuation rejects. The model asks none of these
     * properties of a vehicle network. Phase 5 derives the requirements of
     * this increment from them. A verdict for each requirement of the
     * increment on each route, on a virtual vehicle, answers this. A run in
     * which commands arrive does not.
     */
  }

  item eeArchitectureDecision : IncrementLifecycleDecision {
    doc /*
     * Decide whether the product line admits this zonal vehicle network,
     * with its driving-command route, as its reference vehicle network.
     * Later topologies vary from that reference vehicle network. The other
     * two options are to admit it with named changes or to not admit it. The
     * decision rests on executed cases with a pass or a fail for each
     * requirement of the increment on each route. A fail is a result to
     * record. It is no reason to change a scenario or a criterion until the
     * network passes.
     */
  }

  part def EEVehicleNetworkSystem {
    doc /*
     * Candidate System 1 boundary. In: the driving command of the
     * driver-assistance increment, which its source on the central computer
     * gives. Inside: one vehicle-network topology and an actuation ECU on
     * CAN that receives the command and acts on it. The topology holds the
     * network side of the central computer, one Ethernet backbone, and a CAN
     * bus in each zone. It also holds two zone controllers acting as
     * gateways between the backbone and CAN. As the other route, it includes
     * a direct link from the central computer to the actuation ECU that
     * passes no zone controller. Out: the command that the actuation ECU
     * applies. Two parts of System 1 lie outside this boundary, and neither
     * is an enabling system. They are the driving-command source on the
     * central computer and the Eclipse S-CORE path that carries the command
     * to the vehicle network. Phases 2 and 3 add the actors, the interfaces
     * and the product-line classification. Phases 6 to 8 decide the
     * realization, including the medium of the direct link. The vehicle
     * network is not a member product: this increment admits no member to
     * the governed product-line scope.
     */
  }
  part eeVehicleNetworkSystem : EEVehicleNetworkSystem;

  item eeArchitectureScope : IncrementScope {
    doc /*
     * This increment checks whether the driving-command path keeps, across a
     * zonal vehicle network, the properties the model asks of earlier
     * command paths. It checks both routes in one topology: one central
     * computer, two zone controllers and one Ethernet backbone. It covers
     * one flow, the driving command down to the actuation ECU, for one
     * configuration and at most ten requirements. Phase 5 derives those
     * requirements from the needs of Phase 4 and from REQ-DRIVING-028,
     * REQ-DRIVING-039 and REQ-MW-006. The evidence comes from the replay of
     * a recorded command stream on a virtual vehicle, in Phase 10 of this
     * same increment. A requirement time limit counts on the clock of the
     * virtual vehicle. A verdict on that time limit is no timing claim for a
     * vehicle network. A readiness probe comes before the architecture rests
     * on what it tests. Implementation is not part of this framing slice.
     */
  }

  item eeTopologyInScope : InScopeItem {
    doc /*
     * One vehicle-network topology: one central computer, two zone
     * controllers, one Ethernet backbone between them, and a CAN bus at each
     * zone edge. It also includes a direct link from the central computer to
     * the actuation ECU that passes no zone controller.
     */
  }
  item eeCommandFlowInScope : InScopeItem {
    doc /*
     * The driving command of the driver-assistance increment, down from its
     * source on the central computer to an actuation ECU on CAN.
     */
  }
  item eeCommandRouteInScope : InScopeItem {
    doc /*
     * Two routes of the driving command to the actuation ECU: through the
     * Ethernet backbone and a zone controller, and over the direct link.
     */
  }
  item eeNetworkFaultsInScope : InScopeItem {
    doc /*
     * Vehicle-network faults on the command route are in scope. These faults
     * are one route link going down, and a command lost, delayed, repeated
     * or corrupted on its way.
     */
  }
  item eeVerdictEvidenceInScope : InScopeItem {
    doc /*
     * Evidence is a pass or a fail for each increment requirement on each
     * route, on a virtual vehicle, from replaying a recorded command stream.
     * Each verdict is bound to the route, the topology, the configuration
     * and the revision that ran.
     */
  }

  item eeTimingOutOfScope : OutOfScopeItem {
    doc /*
     * Claims on the timing of the vehicle network, such as latency and jitter
     * budgets, and time synchronisation between its nodes.
     */
  }
  item eeTrafficShapingOutOfScope : OutOfScopeItem {
    doc /*
     * Traffic shaping, and the behavior of the command under competing load
     * on the network.
     */
  }
  item eeDiagnosticsUpdateOutOfScope : OutOfScopeItem {
    doc /* Diagnostics and software update of the ECUs through the zone controllers. */
  }
  item eeSecurityOutOfScope : OutOfScopeItem {
    doc /* Security hardening: segmentation, authenticated messages and link protection. */
  }
  item eeRedundancyOutOfScope : OutOfScopeItem {
    doc /*
     * Redundancy, the operation of the vehicle after the loss of a whole
     * zone, and power modes such as sleep and wake.
     */
  }
  item eeVariabilityOutOfScope : OutOfScopeItem {
    doc /*
     * A second topology, and any variability of the E/E architecture in the
     * product line.
     */
  }
  item eeSensorDataOutOfScope : OutOfScopeItem {
    doc /*
     * Sensor data, such as the vehicle speed, up from an ECU on CAN to the
     * central computer.
     */
  }
  item eeClosedLoopOutOfScope : OutOfScopeItem {
    doc /* Closed loop with a driving simulator through the vehicle network. */
  }
  item eeHardwareEffectsOutOfScope : OutOfScopeItem {
    doc /*
     * Effects of hardware: the physical layer, bit timing on CAN and the
     * timing of microcontrollers.
     */
  }
  item eeSafetyClaimOutOfScope : OutOfScopeItem {
    doc /*
     * Any safety argument, including freedom from interference, and any
     * compliance, type approval or certification claim.
     */
  }

  part eeVerificationEnvironment : System2EngineeringAndAssuranceSystem {
    doc /*
     * A software testbed stands for the vehicle network and runs the network
     * and its nodes as software on virtual links. It replays a recorded
     * stream of driving commands into the Eclipse S-CORE path on the central
     * computer. It takes links down and causes commands to be lost, delayed,
     * repeated or corrupted. It models the vehicle that the actuation ECU
     * drives and records what reaches each node. The testbed with its model
     * of the vehicle is the virtual vehicle of this increment. The testbed,
     * its host, the replay, the fault injection, the vehicle model, the
     * records and the evaluators enable engineering and verification. They
     * are not vehicle features and not contents of the System 1 boundary. The
     * testbed is chosen after a readiness probe; this framing selects none.
     */
  }

  item asmEECommandFromDrivingBaseline : IncrementAssumption {
    doc /*
     * The form of the driving command is the one that the driver-assistance
     * increment, INC-DRIVING-002, fixes at its baseline. That baseline
     * states no cadence of the command as such. Its realization records a
     * readiness probe in which the candidate gave a command for every step
     * of the simulation.
     */
  }
  item asmEESoftwareTestbedStandsIn : IncrementAssumption {
    doc /*
     * A software testbed stands for the vehicle network in function. It gives
     * no hardware timing: a time that it measures is the testbed's, not that
     * of a vehicle network. A verdict holds for that testbed only.
     */
  }
  item asmEEScoreCommandSource : IncrementAssumption {
    doc /*
     * The driving command enters the vehicle network from the Eclipse S-CORE
     * path of the existing increments on the central computer. A readiness
     * probe tests this first. If it does not hold, the owner decides how the
     * increment goes on.
     */
  }

  item gapEESafetyPathArchitecture : IncrementGap {
    doc /*
     * REQ-MW-006 asks each member product to keep a failure of the
     * non-safety middleware integration path from causing an uncontrolled
     * emergency intervention command. It permits a middleware partition with
     * a safety certification or a direct vehicle-command path. It leaves
     * that choice and its containment criteria open per GAP-MW-029. That
     * direct path routes the AEBS emergency intervention command around the
     * middleware (ASM-MW-003, ASM-MW-028, REQ-MW-017). Specifically, it runs
     * from the AEB node to the vehicle command gate on the Linux host. It is
     * not one of the routes that this increment judges, and this increment
     * does not carry that AEBS command. The routes that this increment
     * judges lie after the middleware. Whether a verdict on them bears on
     * that choice is open. The containment criteria stay open, and this
     * increment makes no freedom-from-interference claim.
     *
     * At the baseline decision: deferred to a later increment. Neither the
     * safety-path choice of GAP-MW-029 nor freedom-from-interference
     * containment criteria are within INC-EE-001.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapEEZoneRouteInVehicles : IncrementGap {
    doc /*
     * The public sources in the folder's upstream record describe zone
     * controllers as gateways or aggregators of input and output. They sit
     * between the central computer and the sensors and actuators of their
     * zone. None of these sources shows a production vehicle whose brake
     * command takes a route through a zone controller. One source plans
     * braking among the systems on the Ethernet backbone of a central
     * architecture for 2028. Another places the brake actuators apart from
     * the zone controllers. A third says that moving chassis control into
     * the zones may need more time. Whether vehicles carry a driving command
     * through a zone controller is open. So this increment judges that route
     * and a direct link from the central computer, and takes neither as
     * given.
     *
     * At the baseline decision: accepted as a known limit, open in this
     * baseline. Both routes yield functional pass verdicts on the virtual
     * vehicle; no production-vehicle braking route claim follows.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }
  item gapEEActuationEnd : IncrementGap {
    doc /*
     * In the driving benches the actuation end is an actuation adapter on the
     * host that runs Eclipse S-CORE. The adapter of the closed-loop driving
     * increment applies the stop response of REQ-DRIVING-028. The adapter of
     * the driver-assistance increment rejects a command whose sequence count,
     * check value or issue time fails, and has no stop response. It converts
     * an accepted command into simulator control using the ego vehicle speed
     * from the newest world snapshot (MAP-DRIVING-DA-COMMAND). This
     * increment puts the actuation in an ECU on CAN. Four questions stay
     * open in this framing. First, which element holds each of these duties.
     * Second, where the actuation end obtains a vehicle speed if its command
     * conversion needs one. Third, whether the driving command with its
     * issue time, sequence count and check value fits a CAN frame. Fourth,
     * whether a zone controller that repacks the command from Ethernet to
     * CAN keeps end-to-end detection. This framing changes neither adapter.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * Phases 5 to 10 place validation, application and stop response on the
     * actuation ECU with direct motion set-points requiring no vehicle speed.
     * They carry the 24-byte driving command with its detection parts in one
     * CAN FD frame unpacked intact by the zone controller. They also record
     * pass verdicts for VC-EE-006 to VC-EE-009. The record stays so the
     * phase 2, 5 and 8 comments keep their subject.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }
  item gapEEBrakeHandoff : IncrementGap {
    doc /*
     * The AEBS realization records the hand-off from the vehicle interface
     * to the brake ECU and actuator as an open integration obligation. It
     * deferred the boundary of the brake ECU and actuator to INC-AEBS-008.
     * INC-AEBS-008, the AEBS simulation deployment, uses a vehicle-dynamics
     * test double and makes no brake ECU or actuator claim, so the obligation
     * stays open. This increment carries the driving command of the
     * driver-assistance increment to an actuation ECU on CAN, not an AEBS
     * command. Whether a result of this increment meets that obligation for
     * the AEBS is open, and this increment does not decide it.
     *
     * At the baseline decision: deferred to a later increment. INC-EE-001
     * carries the driver-assistance command and leaves the AEBS brake ECU
     * hand-off open.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapEEStackAndNetworkBoundary : IncrementGap {
    doc /*
     * The platform stack describes one SoC and keeps its hardware layer
     * abstract. The execution-environment shared asset and its feature model
     * describe one vehicle compute target, with an NXP and Zephyr candidate.
     * VehicleNetworkBoundary of the AAOS SDV middleware boundary holds two
     * Ethernet ports and no part. How the vehicle network of this increment
     * relates to them is open for Phases 2 and 3. This framing changes none
     * of them.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * Phases 2, 3 and 8 bind the four compute nodes to the
     * execution-environment model. They place the central network side on
     * the main-side platform stack layers and leave the guest side and
     * VehicleNetworkBoundary untouched. They separate concrete OS, RTOS and
     * board selection into gapEESwRuntimeNotSelected. The record stays so
     * the phase 2, 3 and 8 comments keep their subject.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }
  item gapEENetworkInProductLine : IncrementGap {
    doc /*
     * The governed product-line scope has no element for the vehicle network.
     * This increment admits no member and changes no scope decision. Phase 3
     * classifies the vehicle network against the scope as it then stands.
     *
     * At the baseline decision: deferred to a later increment and to a
     * separate scope decision following ADR 0014 change control. By the owner
     * decision of 2026-11-30, INC-EE-001 holds reference-network admission
     * until a later increment runs a productive E/E simulation.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapEEBenchPlatform : IncrementGap {
    doc /*
     * No bench of the repository runs a vehicle network with zone
     * controllers, a backbone or CAN. The driving benches carry the vehicle
     * control and the speed between hosts over a bench network. The testbed
     * that stands for the vehicle network in this increment is not chosen.
     * Its readiness probe, its cost, its host and whether it runs on one host
     * are open.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * Phase 10 selects, builds and runs the single-host System 2 virtual
     * vehicle bench in campaign EE-S2-20261129 within the owner cloud cap.
     * Residual bench limits stay open in gapEEVerificationEnvironmentOpen.
     * The record stays so the phase 5, 8 and 10 references keep their
     * subject.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }
  item gapEERecordedCommandStream : IncrementGap {
    doc /*
     * The evidence replays a recorded stream of driving commands in the form
     * that the driver-assistance increment fixes. Which recording gives that
     * stream, and how the stream is bound to the revision that made it, is
     * open.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * Phase 10 binds the replay stream by SHA-256 digest to the retained
     * INC-DRIVING-002 S1 actuationAdapter.jsonl recording (50-command slice);
     * single-slice coverage stays open in gapEEVerificationEnvironmentOpen.
     * The record stays so the phase 5 and 10 references keep their subject.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }

  item eeArchitectureCharter : IncrementCharter {
    ref occurrence :>> increment = eeArchitectureIncrement;
    ref part :>> systemOfInterest = eeVehicleNetworkSystem;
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
      "DE4SDV_EEArchitectureFraming",
      "DE4SDV_EEArchitectureOperationalContext",
      "DE4SDV_EEArchitectureCapabilityClassification",
      "DE4SDV_EEArchitectureNeedsRequirements",
      "DE4SDV_EEArchitectureFunctionalArchitecture",
      "DE4SDV_EEArchitectureLogicalArchitecture",
      "DE4SDV_EEArchitecturePhysicalEERealization",
      "DE4SDV_EEArchitecturePhysicalSoftwareRealization",
      "DE4SDV_EEArchitectureVariabilityConfiguration",
      "DE4SDV_EEArchitectureVerificationEvidence"
    );
    attribute :>> expectedReviewEvidence = (
      "owner confirmation of the engineering question and the scope",
      "independent review of the System 1 and System 2 boundary and the nonclaims",
      "repository, smoke and focused regression checks on the reviewed changes",
      "exact-head licensed SysML validation and Syside-generated framing view"
    );
    doc /*
     * Expected artifacts name only content present now, not future packages.
     * Review evidence is expected, not asserted available by this declaration.
     */
  }

  dependency scopeToEEArchitectureQuestion
    from eeArchitectureScope to eeArchitectureQuestion;
  dependency eeArchitectureQuestionToProblem
    from eeArchitectureQuestion to eeArchitectureProblem;

  concern eeArchitectureBoundary : IncrementBoundaryConcern {
    subject increment : EEArchitectureIncrement;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    doc /*
     * Systems engineers and verification engineers need the framing proposal
     * kept distinct from realized, tested or accepted scope. They also need
     * Phase 10 verdicts kept distinct from a network run that only looks
     * right. Those verdicts hold what reaches the actuation against what the
     * requirements ask.
     */
  }

  /* Phase 1: one concern per question of the in-scope items, held by the
   * parties whose interest it states, not only by the roles that check the
   * answer. Each is typed by the SAF concern that asks its question and
   * names the view of a later phase that answers it; that is the viewpoint
   * selection of this phase. The framing viewpoint frames all of them until
   * then. */
  concern eeVehicleCommandConcern : OperationalCapabilityConcern {
    doc /*
     * eeCommandFlowInScope and eeNetworkFaultsInScope, operational part.
     * Vehicle occupants and road users need the vehicle to act on the
     * driving command that its central computer gives across the vehicle
     * network. This holds whichever route the command takes. They also need
     * the vehicle to act on no command that a network fault has made invalid
     * on its way. It states what they expect, not how well the network meets
     * it: no safety, timing or performance claim for a vehicle network
     * follows from it. Answered by the operational story of phase 2.
     */
    subject;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
  }

  concern eeTopologyStructureConcern : PhysicalStructureConcern {
    doc /*
     * eeTopologyInScope. System architects and product-line engineers need
     * to see which elements make up the one vehicle-network topology and
     * each element's role. Those elements are the central computer's network
     * side, the Ethernet backbone, and the CAN bus of each zone. They also
     * include the two zone controllers acting as gateways between the
     * backbone and CAN. The topology further includes the direct link that
     * passes no zone controller and the actuation ECU on CAN. The lifecycle
     * decision is whether the product line admits this topology as its
     * reference vehicle network. How this topology relates to the platform
     * stack and the AAOS SDV middleware vehicle-network boundary is open for
     * phases 2 and 3 (gapEEStackAndNetworkBoundary). Answered by the
     * physical structure definition of phase 8.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder productLineEngineer : ProductLineEngineer;
  }

  concern eeCommandItemConcern : PhysicalLogicalItemMappingConcern {
    doc /*
     * eeCommandFlowInScope. Systems engineers and safety experts need to see
     * which vehicle-network exchange item carries the driving command on
     * each part of its way. That covers the Ethernet backbone, a zone
     * controller and CAN. They also need to see whether each item keeps the
     * command parts by which the actuation detects loss, delay, repetition
     * or corruption. This includes where a zone controller repacks the
     * command from Ethernet to CAN (gapEEActuationEnd). The form of the
     * command is the one that the driver-assistance increment fixes at its
     * baseline (asmEECommandFromDrivingBaseline). Answered by the view of
     * the claimed path in phase 8.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder safetyExpert : SafetyExpert;
  }

  concern eeCommandRouteExchangeConcern : PhysicalInternalExchangeConcern {
    doc /*
     * eeCommandRouteInScope. System architects and systems engineers need to
     * see which vehicle-network elements exchange the driving command on
     * each of the two routes. It travels from the central computer's network
     * side to the actuation ECU through the Ethernet backbone and a zone
     * controller, or over the direct link. They also need to see the
     * boundary interface where the command enters the network from the
     * Eclipse S-CORE path (asmEEScoreCommandSource). This increment takes
     * neither route as given (gapEEZoneRouteInVehicles), and phases 6 to 8
     * decide the medium of the direct link. Answered by the view of the
     * claimed path in phase 8.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  concern eeNetworkFaultResponseConcern : SystemProcessConcern {
    doc /*
     * eeNetworkFaultsInScope. Safety experts and systems engineers need to
     * see the sequence from each vehicle-network fault on the command route
     * to actuation detection and response. This sequence is independent of
     * the elements that realize it. The faults are a route link going down
     * and a command lost, delayed, repeated or corrupted. A time limit on a
     * response counts on the clock of the virtual vehicle. No safety
     * argument follows from it. Answered by the system process of phase 6.
     */
    subject;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  concern eeRouteVerdictConcern : ArgumentationAssuranceConcern {
    doc /*
     * eeVerdictEvidenceInScope. Product-line engineers and verification
     * engineers need the lifecycle decision to rest on a pass or a fail for
     * each increment requirement on each route. Each verdict is bound to the
     * route, the topology, the configuration and the revision that ran. The
     * verdicts come from replaying a recorded command stream whose binding
     * to its producing revision is open (gapEERecordedCommandStream). A
     * verdict holds for the software testbed only
     * (asmEESoftwareTestbedStandsIn) and is no timing claim for a vehicle
     * network, and a fail stays a recorded result. Answered by the
     * argumentation assurance view of phase 10.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  item eeArchitectureBaselineDecision : IncrementBaselineDecision {
    doc /*
     * BL-EE-001-P11. The baseline of INC-EE-001 accepts the E/E
     * vehicle-network increment as built: the SysML model of phases 0 to 10
     * (configured product EE-CONFIG-001). It also accepts the
     * pure-SysML-projected System 2 virtual-vehicle bench at merged commit
     * 95d63671. The bench runs across 4 isolated rootless Podman containers
     * over Eclipse S-CORE LoLa SHM. It uses a Layer-2 Ethernet backbone
     * carrying IEEE 1722 ACF_CAN packets and Linux SocketCAN FD
     * (vxcan/vcan). It carries the INC-DRIVING-002 S1 driving-command stream
     * over both the zone-controller route and the direct link.
     *
     * This answers the framing decision (eeArchitectureDecision) by the
     * owner decision of 2026-11-30. The baseline retains the zonal
     * vehicle-network topology with both routes as a candidate. It does not
     * admit this topology as the reference vehicle network of the product
     * line. Reference vehicle-network admission waits for a later increment
     * that runs a productive E/E simulation. That simulation must cover
     * Ethernet timing, latency and jitter budgets, clock synchronization,
     * traffic shaping and competing network load. It must also cover sensor
     * feedback, closed-loop driving and the safety-path containment choice.
     *
     * The baseline accepts campaign EE-S2-20261129 at merged commit 95d63671
     * (EVID-EE-001 to EVID-EE-019). That campaign covers all 17 runs of the
     * complete phase 5 run set across all three active links. It includes
     * unmodified 95d63671 evaluators, independent audit, and byte-exact
     * source, projected manifest and binary hash reproduction. All ten
     * verification cases (VC-EE-001 to VC-EE-010) yield verdict pass
     * (passBoundedVerification) within the virtual-vehicle claim boundary.
     * Nominal carriage stays within 50 ms on both routes (zone 1.068 to
     * 2.431 ms, direct 0.472 to 1.549 ms). Transit integrity holds across
     * the zone controller with live corrupted frame pass-through and
     * actuation rejection. The non-actuation zone controller records zero
     * actuation frames in all 17 runs. All 12 fault runs latch the -4.0
     * m/s^2 stop response within 200.108 to 201.121 ms of virtual-vehicle
     * time. Offline vxedge 0.30.0 manifest validate exits 0 on the
     * SysML-projected manifests; live container launch uses direct rootless
     * podman run rather than vxedge vehicle up.
     *
     * Accepted as a known limit, open in this baseline: whether production
     * vehicles carry a brake command through a zone controller
     * (gapEEZoneRouteInVehicles).
     *
     * Deferred to a later increment: residual bounded-verification limits of
     * campaign EE-S2-20261129 stay open in gapEEVerificationEnvironmentOpen.
     * Those limits include vxedge vehicle up, live kDelay and
     * zero-prior-command fallback coverage, single-host monotonic time and
     * single-slice replay scope. Product-line scope admission following ADR
     * 0014 change control stays open in gapEENetworkInProductLine. The
     * safety-path choice and containment criteria of GAP-MW-029 stay open in
     * gapEESafetyPathArchitecture. The AEBS brake ECU hand-off obligation
     * stays open in gapEEBrakeHandoff. Central-computer import handover in
     * the HMI display increment stays open in gapEECentralComputerHandover.
     * Concrete System 1 OS, MCU RTOS and vehicle-target hardware selection
     * stays open in gapEESwRuntimeNotSelected.
     *
     * Withdrawn at the baseline decision: seven framing and phase 8 gaps
     * whose premises no longer hold after phases 5 to 10. Their records stay
     * so existing comments and references keep their subject. They are
     * gapEEActuationEnd, gapEEStackAndNetworkBoundary, gapEEBenchPlatform,
     * gapEERecordedCommandStream, gapEENodeSoftwareOpen,
     * gapEEConfigurationNamedByRole and gapEESwImplementationOpen.
     *
     * No hardware timing, safety, freedom-from-interference, on-road,
     * compliance, type-approval, certification, homologation or product-line
     * admission claim follows from this baseline. The bench is System 2
     * engineering equipment, and every verdict holds for the executed
     * virtual-vehicle configuration only (asmEESoftwareTestbedStandsIn).
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }

  view eeArchitectureFramingView {
    viewpoint eeArchitectureFramingViewpoint : IncrementFramingViewpoint {
      frame eeArchitectureBoundary;
      frame eeVehicleCommandConcern;
      frame eeTopologyStructureConcern;
      frame eeCommandItemConcern;
      frame eeCommandRouteExchangeConcern;
      frame eeNetworkFaultResponseConcern;
      frame eeRouteVerdictConcern;
    }
    expose EEArchitectureIncrement;
    expose eeArchitectureIncrement;
    expose eeArchitectureProblem;
    expose eeArchitectureQuestion;
    expose eeArchitectureDecision;
    expose eeArchitectureBaselineDecision;
    expose eeVehicleNetworkSystem;
    expose eeArchitectureScope;
    expose eeArchitectureBoundary;
    expose eeVehicleCommandConcern;
    expose eeTopologyStructureConcern;
    expose eeCommandItemConcern;
    expose eeCommandRouteExchangeConcern;
    expose eeNetworkFaultResponseConcern;
    expose eeRouteVerdictConcern;
    expose eeTopologyInScope;
    expose eeCommandFlowInScope;
    expose eeCommandRouteInScope;
    expose eeNetworkFaultsInScope;
    expose eeVerdictEvidenceInScope;
    expose eeTimingOutOfScope;
    expose eeTrafficShapingOutOfScope;
    expose eeDiagnosticsUpdateOutOfScope;
    expose eeSecurityOutOfScope;
    expose eeRedundancyOutOfScope;
    expose eeVariabilityOutOfScope;
    expose eeSensorDataOutOfScope;
    expose eeClosedLoopOutOfScope;
    expose eeHardwareEffectsOutOfScope;
    expose eeSafetyClaimOutOfScope;
    expose eeArchitectureCharter;
    expose eeVerificationEnvironment;
    expose asmEECommandFromDrivingBaseline;
    expose asmEESoftwareTestbedStandsIn;
    expose asmEEScoreCommandSource;
    expose gapEESafetyPathArchitecture;
    expose gapEEZoneRouteInVehicles;
    expose gapEEActuationEnd;
    expose gapEEBrakeHandoff;
    expose gapEEStackAndNetworkBoundary;
    expose gapEENetworkInProductLine;
    expose gapEEBenchPlatform;
    expose gapEERecordedCommandStream;
    render asTreeDiagram;
  }
}
