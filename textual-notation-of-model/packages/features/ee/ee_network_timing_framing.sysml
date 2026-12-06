/*
 * DE4SDV E/E vehicle-network timing: Phase 0 framing, the Phase 1 concerns
 * and the baseline decision of Phase 11. One increment spans framing,
 * realization, verification on a software testbed for Ethernet timing,
 * traffic shaping under competing load and node clock synchronization, and
 * the baseline decision. The framing asserts no implementation, no runtime
 * result, no product-line admission and no compliance.
 */
package DE4SDV_EENetworkTimingFraming {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_RequirementsKernel::*;
  private import DE4SDV_IncrementWorkflow::IncrementCharter;
  private import DE4SDV_MethodProcess::*;
  private import DE4SDV_MethodViewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_EEArchitectureFraming::eeArchitectureBaselineDecision;
  private import SAF_Viewpoints::*;
  private import Views::*;

  occurrence def EENetworkTimingIncrement :> EngineeringIncrement;

  occurrence <'INC-EE-002'> eeNetworkTimingIncrement : EENetworkTimingIncrement {
    doc /*
     * Owner-requested increment on timing, Ethernet traffic shaping under
     * competing load and clock synchronization. It covers the zonal vehicle
     * network between the central computer and an actuation ECU on CAN. On
     * 2026-11-30, the owner decided to start and frame INC-EE-002, following
     * the Phase 11 baseline of INC-EE-001 (BL-EE-001-P11). BL-EE-001-P11
     * retains the zonal topology as a functional candidate and holds
     * reference vehicle-network admission until a productive E/E simulation
     * covers open areas. Those areas cover Ethernet timing, latency and
     * jitter budgets, clock synchronization, traffic shaping and competing
     * network load. They also cover sensor feedback, closed-loop driving and
     * the safety-path containment choice. Reference vehicle-network admission
     * also requires product-line scope change control under ADR 0014.
     * INC-EE-002 addresses the timing, Ethernet traffic
     * shaping and clock-synchronization rung toward that admission. Phase 2
     * onward and any testbed readiness probe wait for a further decision of
     * the owner. This framing changes neither INC-EE-001 records,
     * INC-DRIVING-002 criteria, the platform stack nor the governed
     * product-line scope. All phases retain this identity. This package holds
     * Phase 0 and the Phase 1 concerns.
     */
  }

  requirement eeNetworkTimingProblem : ProblemStatement {
    subject eeNetworkTimingSubject : EENetworkTimingIncrement;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    doc /*
     * INC-EE-001 (BL-EE-001-P11) established functional command carriage
     * within an unloaded 50 ms virtual-clock bound (REQ-EE-005), transit
     * integrity, route isolation and stop-response behavior. That virtual
     * vehicle ran with zero competing background traffic and a single-host
     * monotonic clock. INC-EE-001 explicitly scoped out competing-load
     * latency and jitter budgets, node clock synchronization
     * (eeTimingOutOfScope), and Ethernet traffic shaping under competing load
     * (eeTrafficShapingOutOfScope). It also scoped out sensor feedback,
     * closed-loop driving and safety arguments. BL-EE-001-P11 therefore
     * retains the zonal topology as a candidate and holds reference
     * vehicle-network admission across those open dimensions. Across the rest
     * of the model, DE4SDV_AAOSSDVMiddlewareBoundary names time
     * synchronization only as an unmodeled boundary item, and
     * DE4SDV_MiddlewareSCOREPhysicalSoftwareRealization records missing
     * host-to-guest time synchronization (GAP-MW-045). Nothing in the model
     * specifies Ethernet traffic shaping, competing-load isolation, node
     * clock synchronization, or bounded competing-load latency and jitter
     * budgets on the zonal vehicle network.
     */
  }

  item eeNetworkTimingQuestion : IncrementEngineeringQuestion {
    doc /*
     * Competing background traffic shares the Ethernet backbone of the zonal
     * vehicle network between the central computer and an actuation ECU on
     * CAN. Do backbone and zone-controller Ethernet traffic shaping and node
     * clock synchronization across the four compute nodes bound
     * driving-command end-to-end latency and jitter? Do they keep them within
     * explicit bounded budgets on both the zone-controller route and the
     * direct link under concurrent backbone load? Do they also preserve
     * INC-EE-001 command-detection, isolation and more than 200 ms of
     * simulation time stop-response properties (REQ-EE-001 to REQ-EE-010)?
     * The model asks no competing-load latency or jitter budget; REQ-EE-005
     * sets only an unloaded 50 ms virtual-clock carriage bound. It also asks
     * no competing-load isolation and no node clock synchronization of the
     * vehicle network. Phase 5 derives the requirements of this increment
     * from Phase 4 stakeholder needs and from the INC-EE-001 command-path
     * properties. A measured pass or fail for each requirement on each route
     * under defined competing-load profiles and clock-offset conditions
     * answers this. Those runs use a software testbed with explicit
     * time-domain boundaries. An unloaded functional run does not answer
     * this.
     */
  }

  item eeNetworkTimingDecision : IncrementLifecycleDecision {
    doc /*
     * Decide whether the timed zonal vehicle network advances toward
     * reference vehicle-network admission. The other options are requiring
     * named architecture or shaping changes, or not advancing. Advancing
     * requires meeting bounded latency, jitter and competing-load
     * requirements on the software testbed using Ethernet traffic shaping
     * and node clock synchronization. Later increments keep closed-loop
     * driving, sensor feedback, hardware-in-the-loop calibration,
     * safety-path containment and ADR 0014 scope change control. The
     * decision rests on executed cases with a pass or a fail for each
     * requirement on each route under competing load. A fail stays a
     * recorded result and is no reason to loosen a budget or profile until
     * the network meets it.
     */
  }

  part def EETimedVehicleNetworkSystem {
    doc /*
     * Candidate System 1 boundary. In: the driving command of INC-DRIVING-002
     * entering from the Eclipse S-CORE path on the central computer.
     * Competing non-safety background traffic from other vehicle domains also
     * enters onto the Ethernet backbone. Inside: the INC-EE-001 zonal vehicle
     * network extended with Ethernet traffic shaping and priority scheduling
     * on the Ethernet backbone and node egress interfaces. Phases 6 to 8
     * realize those switching and queuing elements. Inside also sits time
     * synchronization across the four compute nodes: central computer network
     * side, two zone controllers, and actuation ECU. It includes bounded
     * latency and jitter handling on both the zone-controller route and the
     * direct CAN FD link to the actuation ECU on CAN. Out: the driving
     * command that the actuation ECU applies to the vehicle, plus
     * non-actuation background traffic carried to its non-actuation
     * destination. This keeps the actuation path within its competing-load
     * latency and jitter budgets, with no freedom-from-interference claim.
     * Three System 1 parts lie outside this boundary, and none is an enabling
     * system. They are the central-computer driving-command source, the
     * Eclipse S-CORE path carrying commands to the vehicle network, and
     * external vehicle-domain applications generating background traffic.
     * Phases 1 to 8 add concerns, context, classification, needs,
     * requirements and architecture for shaping and synchronization. The
     * vehicle network is not a member product: this increment admits no
     * member to the governed product-line scope.
     */
  }
  part eeTimedVehicleNetworkSystem : EETimedVehicleNetworkSystem;

  item eeNetworkTimingScope : IncrementScope {
    doc /*
     * This scope asks whether Ethernet traffic shaping on the backbone and
     * zone-controller route keeps driving-command latency and jitter within
     * explicit bounded budgets. It includes node clock synchronization across
     * the INC-EE-001 four-node zonal topology under concurrent Ethernet
     * backbone load. That question covers both the zone-controller route and
     * the direct link for one configuration and at most thirteen requirements.
     * Phase 5 derives those requirements from Phase 4 stakeholder needs and
     * from the command-path properties of INC-EE-001 (REQ-EE-001 to
     * REQ-EE-010). Evidence comes from controlled shaped versus unshaped runs
     * on a Linux software testbed in Phase 10 of this increment. Those runs
     * use defined competing-load profiles and clock-offset conditions. Every
     * measured latency and jitter figure holds on the software testbed kernel
     * clock only and is no hardware NIC, PHY or MCU timing claim. A readiness
     * probe comes before the architecture rests on what it tests.
     * Implementation is not part of this framing slice.
     */
  }

  item eeTimingTopologyReuseInScope : InScopeItem {
    doc /*
     * Reuse of the INC-EE-001 four-node zonal vehicle-network topology
     * carrying the INC-DRIVING-002 driving command on both routes. That
     * topology comprises the central computer network side, Ethernet
     * backbone, two zone controllers, zone CAN FD buses, direct CAN FD link
     * and actuation ECU.
     */
  }
  item eeTimingCompetingLoadInScope : InScopeItem {
    doc /*
     * Defined competing background Ethernet traffic profiles sharing the
     * Ethernet backbone alongside the driving command stream. Profiles
     * include bulk burst and steady non-actuation flows across the backbone
     * and non-actuation zone.
     */
  }
  item eeTimingTrafficShapingInScope : InScopeItem {
    doc /*
     * Ethernet traffic shaping and priority separation on the backbone,
     * compared against an unshaped baseline under the same competing load.
     * Phases 6 to 8 select the mechanism, such as IEEE 802.1Qbv time-aware
     * scheduling, IEEE 802.1Qav credit-based shaping or strict-priority
     * queuing.
     */
  }
  item eeTimingClockSyncInScope : InScopeItem {
    doc /*
     * Time synchronization across the vehicle network nodes, selected in
     * Phases 6 to 8 (such as IEEE 802.1AS / gPTP or bounded per-node
     * clock-offset handling). Scope also includes explicit measurement of
     * clock-offset and drift effects on command issue-time validity and
     * end-to-end latency.
     */
  }
  item eeTimingVerdictEvidenceInScope : InScopeItem {
    doc /*
     * Measured pass or fail verdicts for at most thirteen requirements across
     * both routes on a reproducible software testbed. Verdicts cover
     * end-to-end latency bound, jitter bound, competing-load isolation,
     * clock-offset resilience, and preserved INC-EE-001 command-detection and
     * 200 ms simulation-time stop-response properties. Each verdict binds to
     * topology, shaping configuration, load profile, clock configuration and
     * commit revision.
     */
  }

  item eeTimingClosedLoopOutOfScope : OutOfScopeItem {
    doc /*
     * Closed-loop driving with a vehicle simulator such as CARLA through the
     * vehicle network; candidate for a later increment.
     */
  }
  item eeTimingSensorFeedbackOutOfScope : OutOfScopeItem {
    doc /*
     * Upstream sensor data, such as CAN vehicle speed or perception streams,
     * from ECUs to the central computer; candidate for a later increment.
     */
  }
  item eeTimingHardwareCalibrationOutOfScope : OutOfScopeItem {
    doc /*
     * Physical Ethernet PHY, hardware NIC offload, physical CAN bit timing,
     * real microcontroller RTOS execution and hardware-in-the-loop latency
     * calibration; candidate for a later increment.
     */
  }
  item eeTimingSafetyFFIOutOfScope : OutOfScopeItem {
    doc /*
     * Any safety argument, ASIL allocation, freedom-from-interference proof
     * (GAP-MW-029 / gapEESafetyPathArchitecture), compliance, type approval
     * or certification claim.
     */
  }
  item eeTimingDiagnosticsOtaOutOfScope : OutOfScopeItem {
    doc /*
     * ECU diagnostics and over-the-air software updates through the zone
     * controllers.
     */
  }
  item eeTimingSecurityOutOfScope : OutOfScopeItem {
    doc /*
     * Cryptographic message authentication (SecOC/MACsec), key distribution
     * and security hardening.
     */
  }
  item eeTimingRedundancyPowerOutOfScope : OutOfScopeItem {
    doc /*
     * Fail-operational zone or backbone redundancy, zone-loss failover and
     * vehicle sleep and wake power modes.
     */
  }
  item eeTimingVariabilityOutOfScope : OutOfScopeItem {
    doc /*
     * Multiple E/E topologies and governed product-line variability admission
     * (ADR 0014 change control stays outside this increment).
     */
  }

  part eeNetworkTimingVerificationEnvironment : System2EngineeringAndAssuranceSystem {
    doc /*
     * A Linux software testbed stands for the timed vehicle network and runs
     * the four nodes on virtual Ethernet and CAN FD links. It injects
     * repeatable competing background traffic onto the Ethernet backbone and
     * switches between unshaped and traffic-shaped backbone egress
     * configurations. Egress configurations use kernel queuing disciplines
     * such as Linux tc taprio, tc cbs or mqprio. It exercises software clock
     * synchronization (such as linuxptp across virtual clock interfaces) or
     * controlled per-node clock-offset injection across container namespaces.
     * It captures kernel or software packet timestamps (such as
     * SO_TIMESTAMPING) and replays the recorded driving-command stream into
     * the Eclipse S-CORE path. It also injects network faults and evaluates
     * each requirement fail-closed. The testbed, its host, traffic
     * generators, timestamp probes, clock-offset controls, records and
     * evaluators are System 2 enablers. They are not vehicle features and not
     * part of System 1. Testbed orchestration (vxedge control plane versus a
     * standalone Linux namespace harness) is chosen after a readiness probe;
     * this framing selects none.
     */
  }

  item asmEETimingBuildsOnINC001Baseline : IncrementAssumption {
    doc /*
     * Builds directly on the baselined INC-EE-001 (BL-EE-001-P11) topology,
     * Phase 8 24-byte CAN FD driving-command frame layout (EECommandFrame),
     * and transit detection preservation (REQ-EE-007). It also builds on IEEE
     * 1722 ACF_CAN carriage and the SHA-256-bound INC-DRIVING-002 S1
     * driving-command recording. Phases 5 and 10 set the exact stream slice
     * duration.
     */
  }
  item asmEETimingSoftwareTestbedBounds : IncrementAssumption {
    doc /*
     * A Linux software testbed with kernel queuing disciplines, software
     * clock-sync or clock-offset controls and software timestamping stands in
     * at the software packet-scheduling level. It stands in for Ethernet
     * shaping, competing-load behavior and node clock offsets. It gives no
     * hardware NIC, PHY, hardware PTP clock or MCU timing. Every measured
     * latency and jitter figure belongs to that software testbed on its host
     * kernel, and every verdict holds for that testbed only.
     */
  }
  item asmEETimingControlledLoadComparison : IncrementAssumption {
    doc /*
     * A paired run compares shaped and unshaped backbone configurations on
     * the same host under the exact same competing background traffic
     * profile. That comparison can isolate queuing-discipline effects above
     * host scheduling jitter without hardware timestamps. A readiness probe
     * tests both host kernel support and whether shaping effects remain
     * separable from host noise first. Host kernel support covers TSN queuing
     * disciplines, software timestamping and virtual clock interfaces. If it
     * does not hold, the owner decides how the increment goes on.
     */
  }

  item gapEETimingBudgetsNotSet : IncrementGap {
    doc /*
     * INC-EE-001 REQ-EE-005 fixes a coarse 50 ms nominal virtual-clock
     * carriage bound without competing traffic and sets no jitter or
     * clock-skew bound. No model requirement states concrete end-to-end
     * latency, jitter or clock-offset limits for a driving command under
     * competing load. Phase 5 derives explicit latency, jitter and
     * clock-offset budgets with explicit time-domain bindings.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * Phase 5 defines explicit budgets across REQ-EE-011 to REQ-EE-023, and
     * Phase 10 verifies all thirteen in ee-timed-c2-20261206. The record stays
     * so earlier references keep their subject.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }
  item gapEETimingShapingMechanismOpen : IncrementGap {
    doc /*
     * Which System 1 Ethernet traffic-shaping discipline governs the backbone
     * is open for Phases 6 to 8. Candidate options include IEEE 802.1Qbv
     * time-aware gating, IEEE 802.1Qav credit-based shaping or
     * strict-priority queuing with VLAN priority classes. How competing
     * background traffic classes are parameterized is also open for Phases 6
     * to 8.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * Phase 8 selects IEEE 802.1Q strict-priority VLAN PCP queuing and
     * parameterizes competing flows, verified in SC-EE-008 versus SC-EE-010.
     * Hardware TSN gating belongs to a later increment.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }
  item gapEETimingClockSyncModelOpen : IncrementGap {
    doc /*
     * System 1 node clock synchronization across the four compute nodes is
     * open for Phases 6 to 8. Those phases decide whether it relies on IEEE
     * 802.1AS / gPTP or bounded per-node clock-offset tolerance. How the
     * Linux host testbed emulates or runs that synchronization belongs to the
     * readiness probe and Phase 10 bench selection.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * Phase 8 selects IEEE 802.1AS on Ethernet and CanTSyn on CAN FD, and
     * Phase 10 verifies software clock servos across all four nodes
     * (VC-EE-018). Hardware PTP clocks stay outside this increment.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }
  item gapEETimingTestbedOrchestrationOpen : IncrementGap {
    doc /*
     * System 2 bench orchestration is open until the host readiness probe and
     * Phase 10 bench selection. One option runs through vxedge vehicle up,
     * subject to vxedge all-container and TSN gateway readiness as documented
     * in the folder upstream record. The other extends DE4SDV's Linux
     * namespace harness with veth, tc queuing disciplines or OVS, linuxptp or
     * container clock-offset controls, and vxcan.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * Phase 10 selects and runs isolated Linux ip netns namespaces with
     * offline vxedge 0.35.1 manifest validation in ee-timed-c2-20261206.
     * Residual container-orchestration limits stay open in
     * gapEETimingVerificationEnvironmentOpen.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }
  item gapEETimingHostJitterAndPreemptRt : IncrementGap {
    doc /*
     * Standard cloud VM kernels without PREEMPT_RT and without hardware NIC
     * timestamping add host scheduling noise that can obscure
     * sub-millisecond shaping effects. Separating host-noise outliers from
     * queuing-discipline latency is open for Phase 5 measurement criteria,
     * the host readiness probe and Phase 10. This separation uses measurement
     * criteria and System 2 testbed methods, such as paired unshaped control
     * versus shaped treatment and kernel SO_TIMESTAMPING.
     *
     * At the baseline decision: accepted as a known limit, open in this
     * baseline. Campaign ee-timed-c2-20261206 separates shaped (0.548 ms
     * spread) from unshaped (50.429 ms spread) on non-PREEMPT_RT kernel
     * 7.0.0-1017-gcp without claiming PREEMPT_RT or hardware determinism.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }
  item gapEETimingReferenceAdmissionOpen : IncrementGap {
    doc /*
     * Meeting software-testbed timing, shaping and clock-sync criteria in
     * INC-EE-002 leaves several areas outside this increment. Those areas are
     * closed-loop driving, CAN sensor feedback, hardware-in-the-loop
     * calibration, safety-path containment (gapEESafetyPathArchitecture) and
     * governed product-line scope admission (ADR 0014). Reference
     * vehicle-network admission stays open for the owner decision after
     * INC-EE-002 and follow-up increments.
     *
     * At the baseline decision: deferred to a later increment. Closed-loop
     * driving, CAN sensor feedback, hardware-in-the-loop calibration,
     * safety-path containment and ADR 0014 product-line scope admission stay
     * outside INC-EE-002.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item eeNetworkTimingCharter : IncrementCharter {
    ref occurrence :>> increment = eeNetworkTimingIncrement;
    ref part :>> systemOfInterest = eeTimedVehicleNetworkSystem;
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
      "DE4SDV_EENetworkTimingFraming",
      "DE4SDV_EENetworkTimingOperationalContext",
      "DE4SDV_EENetworkTimingCapabilityClassification",
      "DE4SDV_EENetworkTimingNeedsRequirements",
      "DE4SDV_EENetworkTimingFunctionalArchitecture",
      "DE4SDV_EENetworkTimingLogicalArchitecture",
      "DE4SDV_EENetworkTimingPhysicalEERealization",
      "DE4SDV_EENetworkTimingPhysicalSoftwareRealization",
      "DE4SDV_EENetworkTimingVariabilityConfiguration",
      "DE4SDV_EENetworkTimingVerificationEvidence"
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

  dependency scopeToEENetworkTimingQuestion
    from eeNetworkTimingScope to eeNetworkTimingQuestion;
  dependency eeNetworkTimingQuestionToProblem
    from eeNetworkTimingQuestion to eeNetworkTimingProblem;
  dependency eeNetworkTimingBuildsOnINC001Baseline
    from asmEETimingBuildsOnINC001Baseline to eeArchitectureBaselineDecision;

  concern eeNetworkTimingBoundary : IncrementBoundaryConcern {
    subject increment : EENetworkTimingIncrement;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    doc /*
     * Systems engineers and verification engineers need the Phase 0 framing
     * proposal kept distinct from realized, tested or accepted scope. They
     * also need Phase 10 software-testbed timing verdicts kept distinct from
     * hardware Ethernet or MCU timing budgets and from an unloaded functional
     * run.
     */
  }

  /* Phase 1: one concern per question of the in-scope items, held by the
   * parties whose interest it states, not only by the roles that check the
   * answer. Each is typed by the SAF concern that asks its question and
   * names the view of a later phase that answers it; that is the viewpoint
   * selection of this phase. The framing viewpoint frames all of them, and a
   * view of a later phase that answers a concern frames it as well. */
  concern eeTimedVehicleCommandConcern : OperationalCapabilityConcern {
    doc /*
     * eeTimingTopologyReuseInScope and eeTimingCompetingLoadInScope,
     * operational part. Vehicle occupants and road users need the vehicle to
     * act in time on driving commands from its central computer across the
     * vehicle network. This applies on every route even while other vehicle
     * domains share the network with competing background traffic, applying
     * no untimely or invalid command. It states what they expect, not how
     * well the network meets it: no hardware timing, safety,
     * freedom-from-interference or product-line admission claim follows from
     * it. Answered by the operational story of phase 2.
     */
    subject;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
  }

  concern eeCompetingLoadExchangeConcern : SystemContextExchangeConcern {
    doc /*
     * eeTimingCompetingLoadInScope. Systems engineers and safety experts need
     * to see which external vehicle-domain applications exchange competing
     * non-safety background traffic across the system boundary alongside the
     * driving command. They also need to see which conceptual bulk-burst and
     * steady non-safety background traffic flows enter the vehicle network.
     * Those flows leave toward their non-actuation destination separately
     * from the actuation output to the vehicle, with no
     * freedom-from-interference claim. Concrete competing-load latency and
     * jitter budgets are open for phase 5 (gapEETimingBudgetsNotSet). How
     * competing background traffic classes are parameterized is open for
     * phases 6 to 8 (gapEETimingShapingMechanismOpen). Answered by the system
     * process of phase 6.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder safetyExpert : SafetyExpert;
  }

  concern eeTimingClockBehaviorConcern : SystemProcessConcern {
    doc /*
     * eeTimingClockSyncInScope, behavior part. Safety experts and systems
     * engineers need to see the temporal ordering and sequence from
     * driving-command issue through transit under competing load. That
     * sequence continues through arrival check to actuation response,
     * independent of the elements and protocols that realize synchronization.
     * It covers how clock offset and drift affect command issue-time
     * validity, end-to-end latency and jitter bounds, and preserved
     * INC-EE-001 command-detection and stop-response behavior. Concrete
     * latency, jitter and clock-offset budgets with explicit time-domain
     * bindings are open for phase 5 (gapEETimingBudgetsNotSet). The choice of
     * clock-synchronization mechanism is open for phases 6 to 8
     * (gapEETimingClockSyncModelOpen). No safety argument or hardware timing
     * claim follows from it. Answered by the system process of phase 6.
     */
    subject;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  concern eeTimedTopologyStructureConcern : PhysicalStructureConcern {
    doc /*
     * eeTimingTopologyReuseInScope. System architects and product-line
     * engineers need to see which physical and software elements extend the
     * reused INC-EE-001 four-node zonal vehicle-network topology
     * (asmEETimingBuildsOnINC001Baseline). That topology includes the central
     * computer's network side, Ethernet backbone, two zone controllers, zone
     * CAN FD buses, direct CAN FD link and actuation ECU. They need to see
     * how those elements provide Ethernet traffic shaping, priority queuing
     * and node clock synchronization, plus each element's internal role.
     * Which System 1 traffic-shaping discipline and node
     * clock-synchronization mechanism govern those elements is open for
     * phases 6 to 8 (gapEETimingShapingMechanismOpen,
     * gapEETimingClockSyncModelOpen). Reference vehicle-network admission
     * stays open beyond this increment (gapEETimingReferenceAdmissionOpen).
     * Answered by the physical structure definition of phase 8.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder productLineEngineer : ProductLineEngineer;
  }

  concern eeTrafficShapingPathConcern : PhysicalInternalExchangeConcern {
    doc /*
     * eeTimingTrafficShapingInScope, path part. System architects and systems
     * engineers need to see which internal physical roles exchange the
     * driving command alongside competing background flows. The driving
     * command enters across the Eclipse S-CORE boundary interface. It
     * traverses either the zone-controller route across the shared Ethernet
     * backbone or the direct CAN FD link. That direct link bypasses the
     * backbone and zone controllers under concurrent backbone load. Competing
     * background flows enter across the competing-load boundary interface and
     * leave across the non-actuation boundary interface via the Ethernet
     * backbone and non-actuation zone. Ethernet traffic shaping and priority
     * separation govern backbone and node egress queuing. They keep actuation
     * routes isolated from competing traffic and keep the non-actuation zone
     * free of actuation commands. Which System 1 shaping discipline governs
     * the backbone and how competing background traffic classes are
     * parameterized is open for phases 6 to 8
     * (gapEETimingShapingMechanismOpen). No hardware NIC, PHY or MCU timing
     * claim follows from it. Answered by the view of the claimed path in
     * phase 8.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  concern eeClockSyncAllocationConcern : PhysicalLogicalMappingConcern {
    doc /*
     * eeTimingClockSyncInScope, realization part. System architects and
     * systems engineers need to see which physical and software element roles
     * across the four compute nodes realize the conceptual roles. Those
     * conceptual roles are node clock-synchronization and
     * clock-offset-handling roles (gapEETimingClockSyncModelOpen). The four
     * compute nodes are the central computer network side, two zone
     * controllers on the Ethernet backbone, and the actuation ECU on CAN FD.
     * They also need to see System 1 synchronization roles kept distinct from
     * System 2 software testbed clock controls
     * (asmEETimingSoftwareTestbedBounds). No hardware PTP clock, NIC or MCU
     * timing claim follows from it. Answered by the physical-logical mapping
     * of phase 8.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  concern eeTimingVerdictConcern : ArgumentationAssuranceConcern {
    doc /*
     * eeTimingVerdictEvidenceInScope and eeTimingTrafficShapingInScope,
     * comparison part. Product-line engineers and verification engineers need
     * the lifecycle decision to rest on a measured pass or fail verdict for
     * each increment requirement. Verdicts cover both the zone-controller
     * route and the direct link under paired unshaped and shaped
     * competing-load profiles and clock-offset conditions
     * (asmEETimingControlledLoadComparison). Each verdict binds to topology,
     * shaping configuration, load profile, clock configuration and commit
     * revision. Every measured latency and jitter figure holds for the
     * software testbed on its host kernel only. Those figures make no
     * hardware timing, safety, compliance or reference vehicle-network
     * admission claim (asmEETimingSoftwareTestbedBounds,
     * gapEETimingReferenceAdmissionOpen). Testbed orchestration
     * (gapEETimingTestbedOrchestrationOpen) and separation of host scheduling
     * noise from queuing-discipline latency
     * (gapEETimingHostJitterAndPreemptRt) stay open. Both stay open for phase
     * 5 measurement criteria, the host readiness probe and phase 10, and a
     * fail stays a recorded result. Answered by the argumentation assurance
     * view of phase 10.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  item eeNetworkTimingBaselineDecision : IncrementBaselineDecision {
    doc /*
     * BL-EE-002-P11. The baseline of INC-EE-002 accepts the timed zonal
     * vehicle-network increment as built. It covers Phases 0 to 10
     * (EE-CONFIG-002) and the pure-SysML-projected System 2 timed bench at
     * merged commit eb23f669. The bench runs four isolated Linux ip netns
     * namespaces over Eclipse S-CORE LoLa SHM, shared 10 Mbps Ethernet and
     * SocketCAN FD. It exercises both routes under competing background load.
     *
     * This answers eeNetworkTimingDecision by the owner decision of
     * 2026-12-06. The baseline advances the timed zonal vehicle network as a
     * candidate toward reference vehicle-network admission. That candidate
     * combines IEEE 802.1Q strict-priority shaping with IEEE 802.1AS and
     * CanTSyn clock sync across both routes. It does not admit this topology
     * as the reference vehicle network of the product line. Product-line
     * admission waits for later increments covering closed-loop driving, CAN
     * sensor feedback, hardware-in-the-loop calibration, safety-path
     * containment (gapEESafetyPathArchitecture) and ADR 0014 scope change
     * control.
     *
     * The evidence it accepts: campaign ee-timed-c2-20261206 at merged commit
     * eb23f669 (EVID-EE-020 to EVID-EE-045). That campaign covers all 24
     * judged runs across SC-EE-008 to SC-EE-012 under unmodified eb23f669
     * evaluators, independent audit and off-VM clean checkout hash
     * reproduction. All thirteen verification cases (VC-EE-011 to VC-EE-023)
     * yield verdict pass (passBoundedVerification) within the
     * software-testbed claim boundary. Unaffected carriage stays within
     * 2.004 ms across 20 shaped or direct non-delay runs (limit <= 20.0 ms).
     * Paired shaping tightens spread 92x (0.548 ms in SC-EE-008 versus
     * 50.429 ms in SC-EE-010) at 100.0% background carriage. Fault-free
     * shaped or direct spread spans 0.333 to 0.696 ms across 8 runs (limit
     * <= 5.0 ms). Across 13 synchronized shaped or direct runs without delay
     * or link-down, per-run max clock offset spans 0.867 to 1.667 ms (<=
     * 5.0 ms). All 16 stop runs latch -4.00 m/s^2 in
     * 200.019 to 200.568 ms with zero misfires on all 8 non-stop runs.
     * Transit integrity holds across 4,239 traces with live bad-CRC
     * passthrough at eeTimedActuationZoneController. Offline vxedge 0.35.1
     * manifest validate exits 0 while live runs use isolated ip netns
     * namespaces rather than vxedge vehicle up containers.
     *
     * Accepted as a known limit, open in this baseline: non-PREEMPT_RT host
     * scheduling jitter on cloud kernel 7.0.0-1017-gcp
     * (gapEETimingHostJitterAndPreemptRt).
     *
     * Deferred to a later increment: closed-loop driving, CAN sensor
     * feedback, hardware-in-the-loop calibration, safety-path containment and
     * ADR 0014 product-line scope admission
     * (gapEETimingReferenceAdmissionOpen). It also defers concrete System 1
     * OS, MCU RTOS and vehicle-target hardware board selection
     * (gapEETimedSwRuntimeNotSelected). Residual System 2 bench limits stay
     * deferred in gapEETimingVerificationEnvironmentOpen. Those limits cover
     * vxedge vehicle up containers, CLI-gated SC-EE-011 offset injection,
     * open-loop 200-command replay and planned validation (SC-EE-013 to
     * SC-EE-016).
     *
     * Withdrawn at the baseline decision: seven framing and phase 8 gaps
     * whose premises no longer hold after phases 5 to 10. Records stay so
     * earlier references keep their subject: gapEETimingBudgetsNotSet,
     * gapEETimingShapingMechanismOpen, gapEETimingClockSyncModelOpen,
     * gapEETimingTestbedOrchestrationOpen,
     * gapEETimedConfigurationNamedByRole, gapEETimedNodeSoftwareOpen and
     * gapEETimedSwImplementationOpen.
     *
     * No hardware timing, PREEMPT_RT determinism, operational validation,
     * safety, freedom-from-interference, on-road, compliance, type-approval,
     * certification, homologation or product-line admission claim follows
     * from this baseline. Every verdict holds for the executed
     * software-testbed configuration only (asmEETimingSoftwareTestbedBounds).
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }

  view eeNetworkTimingFramingView {
    viewpoint eeNetworkTimingFramingViewpoint : IncrementFramingViewpoint {
      frame eeNetworkTimingBoundary;
      frame eeTimedVehicleCommandConcern;
      frame eeCompetingLoadExchangeConcern;
      frame eeTimingClockBehaviorConcern;
      frame eeTimedTopologyStructureConcern;
      frame eeTrafficShapingPathConcern;
      frame eeClockSyncAllocationConcern;
      frame eeTimingVerdictConcern;
    }
    expose EENetworkTimingIncrement;
    expose eeNetworkTimingIncrement;
    expose eeNetworkTimingProblem;
    expose eeNetworkTimingQuestion;
    expose eeNetworkTimingDecision;
    expose eeNetworkTimingBaselineDecision;
    expose eeTimedVehicleNetworkSystem;
    expose eeNetworkTimingScope;
    expose eeNetworkTimingBoundary;
    expose eeTimedVehicleCommandConcern;
    expose eeCompetingLoadExchangeConcern;
    expose eeTimingClockBehaviorConcern;
    expose eeTimedTopologyStructureConcern;
    expose eeTrafficShapingPathConcern;
    expose eeClockSyncAllocationConcern;
    expose eeTimingVerdictConcern;
    expose eeTimingTopologyReuseInScope;
    expose eeTimingCompetingLoadInScope;
    expose eeTimingTrafficShapingInScope;
    expose eeTimingClockSyncInScope;
    expose eeTimingVerdictEvidenceInScope;
    expose eeTimingClosedLoopOutOfScope;
    expose eeTimingSensorFeedbackOutOfScope;
    expose eeTimingHardwareCalibrationOutOfScope;
    expose eeTimingSafetyFFIOutOfScope;
    expose eeTimingDiagnosticsOtaOutOfScope;
    expose eeTimingSecurityOutOfScope;
    expose eeTimingRedundancyPowerOutOfScope;
    expose eeTimingVariabilityOutOfScope;
    expose eeNetworkTimingCharter;
    expose eeNetworkTimingVerificationEnvironment;
    expose asmEETimingBuildsOnINC001Baseline;
    expose asmEETimingSoftwareTestbedBounds;
    expose asmEETimingControlledLoadComparison;
    expose gapEETimingBudgetsNotSet;
    expose gapEETimingShapingMechanismOpen;
    expose gapEETimingClockSyncModelOpen;
    expose gapEETimingTestbedOrchestrationOpen;
    expose gapEETimingHostJitterAndPreemptRt;
    expose gapEETimingReferenceAdmissionOpen;
    render asTreeDiagram;
  }
}
