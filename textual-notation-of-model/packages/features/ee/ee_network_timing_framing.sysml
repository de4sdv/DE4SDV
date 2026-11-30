/*
 * DE4SDV E/E vehicle-network timing: Phase 0 framing only.
 * One increment spans framing, realization and verification on a software
 * testbed for Ethernet timing, traffic shaping under competing load and node
 * clock synchronization. The framing asserts no implementation, no runtime
 * result, no product-line admission and no compliance.
 */
package DE4SDV_EENetworkTimingFraming {
  private import DE4SDV_MethodContext::*;
  private import DE4SDV_IncrementWorkflow::IncrementCharter;
  private import DE4SDV_MethodProcess::*;
  private import DE4SDV_MethodViewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_EEArchitectureFraming::eeArchitectureBaselineDecision;
  private import Views::*;

  part def EENetworkTimingIncrement :> EngineeringIncrement;

  part <'INC-EE-002'> eeNetworkTimingIncrement : EENetworkTimingIncrement {
    doc /*
     * Owner-requested increment on timing, Ethernet traffic shaping under
     * competing load and clock synchronization for the zonal vehicle network
     * between the central computer and an actuation ECU on CAN. The owner
     * decided on 2026-11-30 to start INC-EE-002 and frame it now, following
     * the Phase 11 baseline of INC-EE-001 (BL-EE-001-P11), which retains the
     * zonal topology as a functional candidate and holds reference
     * vehicle-network admission until a productive E/E simulation covers
     * Ethernet timing, latency and jitter budgets, clock synchronization,
     * traffic shaping and competing network load, sensor feedback and
     * closed-loop driving, and the safety-path containment choice (with
     * product-line scope change control under ADR 0014). INC-EE-002 addresses
     * the timing, Ethernet traffic shaping and clock-synchronization rung
     * toward that admission. Later phases and any testbed readiness probe
     * wait for a further decision of the owner. This framing changes neither
     * INC-EE-001 records, INC-DRIVING-002 criteria, the platform stack nor
     * the governed product-line scope. All phases retain this identity. This
     * package holds Phase 0 only.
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
     * (within an unloaded 50 ms virtual-clock bound under REQ-EE-005),
     * transit integrity, route isolation and stop-response behavior on a
     * virtual vehicle with zero competing background traffic and a
     * single-host monotonic clock, while explicitly scoping out competing-load
     * latency and jitter budgets, node clock synchronization
     * (eeTimingOutOfScope), Ethernet traffic shaping under competing load
     * (eeTrafficShapingOutOfScope), sensor feedback, closed-loop driving and
     * safety arguments. BL-EE-001-P11 therefore retains the zonal topology as
     * a candidate and holds reference vehicle-network admission across those
     * open dimensions. Across the rest of the model,
     * DE4SDV_AAOSSDVMiddlewareBoundary names time synchronization only as an
     * unmodeled boundary item, and
     * DE4SDV_MiddlewareSCOREPhysicalSoftwareRealization records missing
     * host-to-guest time synchronization (GAP-MW-045). Nothing in the model
     * specifies Ethernet traffic shaping, competing-load isolation, node
     * clock synchronization, or bounded competing-load latency and jitter
     * budgets on the zonal vehicle network.
     */
  }

  part eeNetworkTimingQuestion : IncrementEngineeringQuestion {
    doc /*
     * When competing background traffic shares the Ethernet backbone of the
     * zonal vehicle network between the central computer and an actuation ECU
     * on CAN, do Ethernet traffic shaping on the backbone and zone-controller
     * route together with node clock synchronization across the four compute
     * nodes keep the driving command's end-to-end latency and jitter within
     * explicit bounded budgets on both the zone-controller route and the
     * direct link under concurrent backbone load, while preserving the
     * command-detection, isolation and more than 200 ms of simulation time
     * stop-response properties of INC-EE-001 (REQ-EE-001 to REQ-EE-010)? The
     * model asks no competing-load latency or jitter budget (REQ-EE-005 sets
     * only an unloaded 50 ms virtual-clock carriage bound), no competing-load
     * isolation and no node clock synchronization of the vehicle network.
     * Phase 5 derives the requirements of this increment from Phase 4
     * stakeholder needs and from the INC-EE-001 command-path properties. A
     * measured pass or fail for each requirement on each route under defined
     * competing-load profiles and clock-offset conditions, on a software
     * testbed with explicit time-domain boundaries, answers this. An unloaded
     * functional run does not.
     */
  }

  part eeNetworkTimingDecision : IncrementLifecycleDecision {
    doc /*
     * Decide whether the zonal vehicle network with Ethernet traffic shaping
     * and node clock synchronization meets its bounded latency, jitter and
     * competing-load requirements on the software testbed to advance toward
     * reference vehicle-network admission (leaving closed-loop driving,
     * sensor feedback, hardware-in-the-loop calibration, safety-path
     * containment and ADR 0014 scope change control for later increments),
     * requires named architecture or shaping changes, or does not advance.
     * The decision rests on executed cases with a pass or a fail for each
     * requirement on each route under competing load. A fail stays a recorded
     * result and is no reason to loosen a budget or profile until the network
     * meets it.
     */
  }

  part def EETimedVehicleNetworkSystem {
    doc /*
     * Candidate System 1 boundary. In: the driving command of INC-DRIVING-002
     * entering from the Eclipse S-CORE path on the central computer, plus
     * competing non-safety background traffic offered onto the Ethernet
     * backbone from other vehicle domains. Inside: the INC-EE-001 zonal
     * vehicle network extended with Ethernet traffic shaping and priority
     * scheduling on the Ethernet backbone and node egress interfaces
     * (switching and queuing elements realized in Phases 6 to 8), time
     * synchronization across the four compute nodes (network side of the
     * central computer, two zone controllers, actuation ECU), and bounded
     * latency and jitter handling on both the zone-controller route and the
     * direct CAN FD link down to the actuation ECU on CAN. Out: the driving
     * command that the actuation ECU applies to the vehicle, and the
     * non-actuation background traffic carried to its non-actuation
     * destination while keeping the actuation path within its competing-load
     * latency and jitter budgets (with no freedom-from-interference claim).
     * Three System 1 parts lie outside this boundary and none is an enabling
     * system: the driving-command source on the central computer, the Eclipse
     * S-CORE path carrying the command to the vehicle network, and the
     * external vehicle-domain applications generating background traffic.
     * Phases 1 to 8 add concerns, context, classification, needs,
     * requirements and architecture for shaping and synchronization. The
     * vehicle network is not a member product: this increment admits no
     * member to the governed product-line scope.
     */
  }
  part eeTimedVehicleNetworkSystem : EETimedVehicleNetworkSystem;

  part eeNetworkTimingScope : IncrementScope {
    doc /*
     * Whether Ethernet traffic shaping on the backbone and zone-controller
     * route together with node clock synchronization across the INC-EE-001
     * four-node zonal topology keep the driving command's end-to-end latency
     * and jitter within explicit bounded budgets across both the
     * zone-controller route and the direct link under concurrent Ethernet
     * backbone load, for one configuration and with at most ten requirements.
     * Phase 5 derives those requirements from Phase 4 stakeholder needs and
     * from the command-path properties of INC-EE-001 (REQ-EE-001 to
     * REQ-EE-010). Evidence comes from controlled shaped versus unshaped runs
     * under defined competing-load profiles and clock-offset conditions on a
     * Linux software testbed in Phase 10 of this increment. Every measured
     * latency and jitter figure holds on the software testbed kernel clock
     * only and is no hardware NIC, PHY or MCU timing claim. A readiness probe
     * comes before the architecture rests on what it tests. Implementation is
     * not part of this framing slice.
     */
  }

  part eeTimingTopologyReuseInScope : InScopeItem {
    doc /*
     * Reuse of the INC-EE-001 four-node zonal vehicle-network topology
     * (central computer network side, Ethernet backbone, two zone
     * controllers, zone CAN FD buses, direct CAN FD link and actuation ECU)
     * carrying the INC-DRIVING-002 driving command on both routes.
     */
  }
  part eeTimingCompetingLoadInScope : InScopeItem {
    doc /*
     * Defined competing background Ethernet traffic profiles sharing the
     * Ethernet backbone alongside the driving command stream, including bulk
     * burst and steady non-actuation flows across the backbone and
     * non-actuation zone.
     */
  }
  part eeTimingTrafficShapingInScope : InScopeItem {
    doc /*
     * Ethernet traffic shaping and priority separation on the backbone (such
     * as IEEE 802.1Qbv time-aware scheduling, IEEE 802.1Qav credit-based
     * shaping or strict-priority queuing, selected in Phases 6 to 8) compared
     * against an unshaped baseline under the same competing load.
     */
  }
  part eeTimingClockSyncInScope : InScopeItem {
    doc /*
     * Time synchronization across the vehicle network nodes (such as IEEE
     * 802.1AS / gPTP or bounded per-node clock-offset handling, selected in
     * Phases 6 to 8) and explicit measurement of clock-offset and drift
     * effects on command issue-time validity and end-to-end latency.
     */
  }
  part eeTimingVerdictEvidenceInScope : InScopeItem {
    doc /*
     * Measured pass or fail verdicts for at most ten requirements (end-to-end
     * latency bound, jitter bound, competing-load isolation, clock-offset
     * resilience, and preserved INC-EE-001 command-detection and 200 ms
     * simulation-time stop-response properties) across both routes on a
     * reproducible software testbed, bound to topology, shaping
     * configuration, load profile, clock configuration and commit revision.
     */
  }

  part eeTimingClosedLoopOutOfScope : OutOfScopeItem {
    doc /*
     * Closed-loop driving with a vehicle simulator such as CARLA through the
     * vehicle network; candidate for a later increment.
     */
  }
  part eeTimingSensorFeedbackOutOfScope : OutOfScopeItem {
    doc /*
     * Upstream sensor data, such as CAN vehicle speed or perception streams,
     * from ECUs to the central computer; candidate for a later increment.
     */
  }
  part eeTimingHardwareCalibrationOutOfScope : OutOfScopeItem {
    doc /*
     * Physical Ethernet PHY, hardware NIC offload, physical CAN bit timing,
     * real microcontroller RTOS execution and hardware-in-the-loop latency
     * calibration; candidate for a later increment.
     */
  }
  part eeTimingSafetyFFIOutOfScope : OutOfScopeItem {
    doc /*
     * Any safety argument, ASIL allocation, freedom-from-interference proof
     * (GAP-MW-029 / gapEESafetyPathArchitecture), compliance, type approval
     * or certification claim.
     */
  }
  part eeTimingDiagnosticsOtaOutOfScope : OutOfScopeItem {
    doc /*
     * ECU diagnostics and over-the-air software updates through the zone
     * controllers.
     */
  }
  part eeTimingSecurityOutOfScope : OutOfScopeItem {
    doc /*
     * Cryptographic message authentication (SecOC/MACsec), key distribution
     * and security hardening.
     */
  }
  part eeTimingRedundancyPowerOutOfScope : OutOfScopeItem {
    doc /*
     * Fail-operational zone or backbone redundancy, zone-loss failover and
     * vehicle sleep and wake power modes.
     */
  }
  part eeTimingVariabilityOutOfScope : OutOfScopeItem {
    doc /*
     * Multiple E/E topologies and governed product-line variability admission
     * (ADR 0014 change control stays outside this increment).
     */
  }

  part eeNetworkTimingVerificationEnvironment : System2EngineeringAndAssuranceSystem {
    doc /*
     * A Linux software testbed stands for the timed vehicle network: it runs
     * the four nodes on virtual Ethernet and CAN FD links, injects repeatable
     * competing background traffic onto the Ethernet backbone, switches
     * between unshaped and traffic-shaped backbone egress configurations
     * (such as Linux tc taprio, tc cbs or mqprio queuing disciplines),
     * exercises software clock synchronization (such as linuxptp across
     * virtual clock interfaces) or controlled per-node clock-offset injection
     * across container namespaces, captures kernel or software packet
     * timestamps (such as SO_TIMESTAMPING), replays the recorded
     * driving-command stream into the Eclipse S-CORE path, injects network
     * faults, and evaluates each requirement fail-closed. The testbed, its
     * host, traffic generators, timestamp probes, clock-offset controls,
     * records and evaluators are System 2 enablers, not vehicle features and
     * not part of System 1. Testbed orchestration (vxedge control plane
     * versus a standalone Linux namespace harness) is chosen after a
     * readiness probe; this framing selects none.
     */
  }

  part asmEETimingBuildsOnINC001Baseline : IncrementAssumption {
    doc /*
     * Builds directly on the baselined INC-EE-001 (BL-EE-001-P11) topology,
     * Phase 8 24-byte CAN FD driving-command frame layout (EECommandFrame),
     * transit detection preservation (REQ-EE-007), IEEE 1722 ACF_CAN carriage
     * and the SHA-256-bound INC-DRIVING-002 S1 driving-command recording
     * (with exact stream slice duration set in Phases 5 and 10).
     */
  }
  part asmEETimingSoftwareTestbedBounds : IncrementAssumption {
    doc /*
     * A Linux software testbed with kernel queuing disciplines, software
     * clock-sync or clock-offset controls and software timestamping stands in
     * for Ethernet shaping, competing-load behavior and node clock offsets at
     * the software packet-scheduling level. It gives no hardware NIC, PHY,
     * hardware PTP clock or MCU timing: every measured latency and jitter
     * figure belongs to that software testbed on its host kernel, and every
     * verdict holds for that testbed only.
     */
  }
  part asmEETimingControlledLoadComparison : IncrementAssumption {
    doc /*
     * Comparing shaped and unshaped backbone configurations under the exact
     * same competing background traffic profile on the same host can isolate
     * queuing-discipline effects above host scheduling jitter without
     * hardware timestamps. A readiness probe tests both host kernel support
     * (TSN queuing disciplines, software timestamping and virtual clock
     * interfaces) and whether shaping effects remain separable from host
     * noise first. If it does not hold, the owner decides how the increment
     * goes on.
     */
  }

  part gapEETimingBudgetsNotSet : IncrementGap {
    doc /*
     * INC-EE-001 REQ-EE-005 fixes a coarse 50 ms nominal virtual-clock
     * carriage bound without competing traffic and sets no jitter or
     * clock-skew bound. No model requirement states concrete end-to-end
     * latency, jitter or clock-offset limits for a driving command under
     * competing load. Phase 5 derives explicit latency, jitter and
     * clock-offset budgets with explicit time-domain bindings.
     */
  }
  part gapEETimingShapingMechanismOpen : IncrementGap {
    doc /*
     * Which System 1 Ethernet traffic-shaping discipline governs the backbone
     * (IEEE 802.1Qbv time-aware gating, IEEE 802.1Qav credit-based shaping or
     * strict-priority queuing with VLAN priority classes) and how competing
     * background traffic classes are parameterized is open for Phases 6 to 8.
     */
  }
  part gapEETimingClockSyncModelOpen : IncrementGap {
    doc /*
     * Whether System 1 node clock synchronization across the four compute
     * nodes relies on IEEE 802.1AS / gPTP or bounded per-node clock-offset
     * tolerance is open for Phases 6 to 8; how the Linux host testbed
     * emulates or runs that synchronization belongs to the readiness probe
     * and Phase 10 bench selection.
     */
  }
  part gapEETimingTestbedOrchestrationOpen : IncrementGap {
    doc /*
     * Whether the System 2 bench runs through vxedge vehicle up (subject to
     * vxedge all-container and TSN gateway readiness as documented in the
     * folder upstream record) or extends DE4SDV's Linux namespace harness
     * (veth, tc queuing disciplines or OVS, linuxptp or container
     * clock-offset controls, and vxcan) is open until the host readiness
     * probe and Phase 10 bench selection.
     */
  }
  part gapEETimingHostJitterAndPreemptRt : IncrementGap {
    doc /*
     * Standard cloud VM kernels without PREEMPT_RT and without hardware NIC
     * timestamping add host scheduling noise that can obscure
     * sub-millisecond shaping effects. How the measurement criteria and
     * System 2 testbed separate host-noise outliers from queuing-discipline
     * latency (such as paired unshaped control versus shaped treatment and
     * kernel SO_TIMESTAMPING) is open for Phase 5 measurement criteria, the
     * host readiness probe and Phase 10.
     */
  }
  part gapEETimingReferenceAdmissionOpen : IncrementGap {
    doc /*
     * Meeting software-testbed timing, shaping and clock-sync criteria in
     * INC-EE-002 leaves closed-loop driving, CAN sensor feedback,
     * hardware-in-the-loop calibration, safety-path containment
     * (gapEESafetyPathArchitecture) and governed product-line scope admission
     * (ADR 0014) outside this increment; reference vehicle-network admission
     * stays open for the owner decision after INC-EE-002 and follow-up
     * increments.
     */
  }

  part eeNetworkTimingCharter : IncrementCharter {
    ref part :>> increment = eeNetworkTimingIncrement;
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
      "DE4SDV_EENetworkTimingFraming"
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
     * proposal kept distinct from realized, tested or accepted scope, and the
     * software-testbed timing verdicts of Phase 10 kept distinct from
     * hardware Ethernet or MCU timing budgets and from an unloaded functional
     * run.
     */
  }

  view eeNetworkTimingFramingView {
    viewpoint eeNetworkTimingFramingViewpoint : IncrementFramingViewpoint {
      frame eeNetworkTimingBoundary;
    }
    expose EENetworkTimingIncrement;
    expose eeNetworkTimingIncrement;
    expose eeNetworkTimingProblem;
    expose eeNetworkTimingQuestion;
    expose eeNetworkTimingDecision;
    expose eeTimedVehicleNetworkSystem;
    expose eeNetworkTimingScope;
    expose eeNetworkTimingBoundary;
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
