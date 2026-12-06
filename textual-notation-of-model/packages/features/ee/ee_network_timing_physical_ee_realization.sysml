/*
 * DE4SDV E/E vehicle-network timing physical E/E realization.
 *
 * INC-EE-002, phase 8: the E/E realization of the timed zonal vehicle network.
 * Which nodes, links, wire frames and priority-shaping and synchronization
 * protocols realize the five logical elements of phase 7?
 *
 * The realization (owner decisions of 2026-12-05):
 *
 * - Phase 8 realizes the timed vehicle network in two packages. This E/E
 *   realization places its four compute nodes, four links, wire frames and
 *   network protocols. A second software realization places node software,
 *   execution layers, local hardware abstraction boundaries and
 *   SoftwareToNodeAssignment allocations. This package places no software.
 * - Ethernet traffic shaping uses IEEE 802.1Q strict-priority queuing with
 *   VLAN Priority Code Point (PCP) classes on the Ethernet backbone and
 *   compute-node egress interfaces. Driving-command IEEE 1722 packets,
 *   IEEE 802.1AS clock-synchronization packets and pre-run startup identity
 *   packets use the high-priority class. Competing non-safety background
 *   Ethernet frames use the lower-priority best-effort class.
 * - Node clock synchronization spans all four compute nodes. It uses
 *   IEEE 802.1AS (gPTP) on the Ethernet backbone and AUTOSAR-style CAN FD time
 *   synchronization (CanTSyn Sync and Follow-Up frames) on CAN FD. The central
 *   computer network side acts as Ethernet Grandmaster and direct CAN FD Time
 *   Master. Both zone controllers follow IEEE 802.1AS from the backbone. The
 *   actuation zone controller acts as zone CAN FD Time Master. The actuation
 *   ECU follows CanTSyn on the active route.
 * - Driving-command carriage reuses the INC-EE-001 wire contract unchanged
 *   (asmEETimingBuildsOnINC001Baseline). The central computer network side
 *   takes each driving command directly from the Eclipse S-CORE path without a
 *   vehicle signal broker. It builds one 24-byte CAN FD frame unchanged. On
 *   the zone route, it encapsulates that frame inside an IEEE 1722 packet on
 *   the Ethernet backbone. On the direct route, it sends that frame over the
 *   direct CAN FD link. The actuation zone controller unpacks the frame onto
 *   its zone CAN FD bus and repacks nothing. Every node and link preserves the
 *   three detection parts unchanged (REQ-EE-020).
 * - Startup identity readback runs once before each run's first driving
 *   command across all three remote compute nodes (REQ-EE-023). The actuation
 *   ECU, actuation zone controller and other zone controller each send their
 *   build and configuration identity over existing links to the central
 *   computer network side. Neither runtime diagnostics, software updates
 *   (eeTimingDiagnosticsOtaOutOfScope) nor upstream CAN sensor data
 *   (eeTimingSensorFeedbackOutOfScope) enter this boundary.
 *
 * Alternatives recorded and not selected:
 *
 * - ALT-EE-TIMING-QBV-001: IEEE 802.1Qbv time-aware gating with cyclic gate
 *   schedules on Ethernet egress. Retained as a later hardware-TSN candidate.
 *   The host readiness probe of 2026-12-05 shows software time-aware queuing
 *   stalls under rate-limited child queues on the target Linux testbed kernel.
 *   IEEE 802.1Q strict-priority queuing keeps exact 1:1 structural parity with
 *   the shared-capacity software testbed for paired SC-EE-008 and SC-EE-010
 *   comparison.
 * - ALT-EE-TIMING-QAV-001: IEEE 802.1Qav credit-based shaping. Credit-based
 *   shaping targets continuous rate-paced streams rather than 10 Hz cyclic
 *   driving commands competing against bulk background bursts.
 * - ALT-EE-TIMING-NOSYNC-001: bounded per-node clock-offset tolerance without
 *   an active node clock-synchronization protocol on the links. That leaves
 *   node clock-synchronization elements unmodeled across the four compute
 *   nodes (REQ-EE-011) and leaves cumulative clock drift unbounded (REQ-EE-018).
 * - Inherited INC-EE-001 non-selections remain unselected: ALT-EE-VSSBROKER-001,
 *   ALT-EE-SIGNALGATEWAY-001 and ALT-EE-CLASSICALCAN-001.
 *
 * All four compute nodes, four links and wire items belong to System 1. The
 * actuated vehicle and the non-actuation traffic destination sit outside as
 * System 1 context sinks. The Linux software testbed stands in for them as
 * System 2. An allocation here assigns responsibility only and makes no
 * deployment, execution or runtime claim. A signal mapping makes no
 * interoperability claim. Nothing in this package claims that a requirement is
 * met or that a verification case ran. No hardware timing, safety,
 * freedom-from-interference or product-line admission claim holds here.
 */
package DE4SDV_EENetworkTimingPhysicalEERealization {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_MethodProcess::SystemToSoftwareSignalMappingCandidate;
  private import DE4SDV_MethodProcess::LogicalToSoftwareSignalMappingRecord;
  private import DE4SDV_MethodProcess::SignalMappingDisposition;
  private import DE4SDV_TraceVocabulary::PhysicalEERealization;
  private import DE4SDV_ExecutionEnvironments::ComputeNode;
  private import DE4SDV_DriverAssistancePhysicalSoftwareRealization::DrivingCommandEventPayload;
  private import DE4SDV_EENetworkTimingFraming::asmEETimingBuildsOnINC001Baseline;
  private import DE4SDV_EENetworkTimingFraming::gapEETimingShapingMechanismOpen;
  private import DE4SDV_EENetworkTimingFraming::gapEETimingClockSyncModelOpen;
  private import DE4SDV_EENetworkTimingFraming::gapEETimingHostJitterAndPreemptRt;
  private import DE4SDV_EENetworkTimingFraming::gapEETimingTestbedOrchestrationOpen;
  private import DE4SDV_EENetworkTimingFraming::eeTimingDiagnosticsOtaOutOfScope;
  private import DE4SDV_EENetworkTimingFraming::eeTimingSensorFeedbackOutOfScope;
  private import DE4SDV_EENetworkTimingFraming::eeTimedTopologyStructureConcern;
  private import DE4SDV_EENetworkTimingFraming::eeClockSyncAllocationConcern;
  private import DE4SDV_EENetworkTimingFraming::eeTrafficShapingPathConcern;
  private import DE4SDV_EENetworkTimingOperationalContext::CompetingBackgroundTraffic;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedDrivingCommandInput;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedActuationOutput;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedElementIdentityReport;
  private import DE4SDV_EENetworkTimingLogicalArchitecture::EETimedVehicleNetworkLogicalSystem;
  private import DE4SDV_EENetworkTimingNeedsRequirements::reqTimedTopologyExtendsZonalRoutes;
  private import DE4SDV_EENetworkTimingNeedsRequirements::reqIsolateActiveRouteAndBackgroundPath;
  private import DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_Acceleration;
  private import DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_SteeringAngle;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* ─── The wire items on the links ─── */

  item def EETimedCommandFrame :> EETimedDrivingCommandInput {
    doc /*
     * Driving command on CAN FD links: one CAN FD frame per command, reusing
     * the INC-EE-001 layout (asmEETimingBuildsOnINC001Baseline). The central
     * computer network side builds this frame unchanged from the five parts it
     * takes. The actuation ECU receives the exact bytes on both routes
     * (REQ-EE-014, REQ-EE-020). Beside the inherited steering angle and
     * acceleration, two attributes carry DE4SDV_VSS_Extensions command
     * signals. eeTimedSteeringAngleSignal holds steeringAngle in degrees,
     * positive to the left. eeTimedAccelerationSignal holds acceleration in
     * m/s², negative to decelerate. The issue time, sequence count and CRC-32
     * check value are protocol fields, no vehicle signal. The frame layout
     * configuration sets the CAN FD identifier and byte layout
     * (gapEETimedConfigurationNamedByRole).
     */
    attribute eeTimedSteeringAngleSignal : Vehicle_ADAS_Driving_Command_SteeringAngle;
    attribute eeTimedAccelerationSignal : Vehicle_ADAS_Driving_Command_Acceleration;
  }

  item def EETimedCommandPacket {
    doc /*
     * IEEE 1722 ACF_CAN Ethernet packet carrying one EETimedCommandFrame over
     * the Ethernet backbone from the central computer network side to the
     * actuation zone controller. Tagged in the high-priority IEEE 802.1Q VLAN
     * PCP class so strict-priority queuing protects command carriage under
     * competing load (REQ-EE-016, REQ-EE-017). Nothing in the packet changes
     * any part of the carried frame (REQ-EE-020). Frame layout and shaping
     * configurations fix its stream, address and PCP value
     * (gapEETimedConfigurationNamedByRole). A vehicle-network packet, no
     * vehicle signal (MAP-EE-TIMED-ZONE-ROUTE-PACKET).
     */
    item eeTimedCarriedFrame : EETimedCommandFrame;
  }

  item def EETimedBackgroundEthernetFrame :> CompetingBackgroundTraffic {
    doc /*
     * Competing non-safety background Ethernet frame carrying bulk-burst or
     * steady flows across the background path (REQ-EE-013, REQ-EE-015). Tagged
     * in the lower-priority IEEE 802.1Q VLAN PCP best-effort class on the
     * Ethernet backbone. Travels solely from the central computer network side
     * through the Ethernet backbone and the other zone controller to the
     * non-actuation destination. Carries no driving command and no vehicle
     * signal. Shaping and traffic-class configurations fix its PCP value and
     * destination address (gapEETimedConfigurationNamedByRole).
     */
  }

  item def EETimedEthernetClockSyncPacket {
    doc /*
     * IEEE 802.1AS (gPTP) Sync or Follow-Up Ethernet packet on the Ethernet
     * backbone. It carries the central computer network node's synchronized
     * time base to both zone controllers (REQ-EE-011, REQ-EE-018). Tagged in
     * the high-priority IEEE 802.1Q VLAN PCP class so competing background
     * bursts do not starve Ethernet clock synchronization. Protocol
     * time-synchronization packet, no vehicle signal. Clock-synchronization
     * configuration sets its sync interval and domain parameters
     * (gapEETimedConfigurationNamedByRole).
     */
  }

  item def EETimedCanClockSyncFrame {
    doc /*
     * AUTOSAR-style CAN FD time-synchronization (CanTSyn Sync or Follow-Up)
     * frame carrying the synchronized time base to the actuation ECU
     * (REQ-EE-011, REQ-EE-018). On the zone-controller route, the actuation
     * zone controller sends it over its zone CAN FD bus. On the direct route,
     * the central computer network side sends it over the direct CAN FD link.
     * Protocol time-synchronization frame, no vehicle signal.
     * Clock-synchronization configuration sets its CAN FD identifier and sync
     * interval (gapEETimedConfigurationNamedByRole).
     */
  }

  item def EETimedNodeIdentityFrame :> EETimedElementIdentityReport {
    doc /*
     * Startup identity CAN FD frame sent once by a remote compute node before
     * the central computer network side takes the first driving command
     * (REQ-EE-023). Carries that node's build commit, source diff digest,
     * configuration file SHA-256 digests and external runtime settings
     * verbatim. Frame layout configuration sets its identifier and layout
     * (gapEETimedConfigurationNamedByRole). Startup configuration metadata, no
     * vehicle signal, no sensor data (eeTimingSensorFeedbackOutOfScope) and no
     * runtime diagnostics (eeTimingDiagnosticsOtaOutOfScope).
     */
  }

  item def EETimedNodeIdentityPacket {
    doc /*
     * IEEE 1722 Ethernet packet holding one EETimedNodeIdentityFrame sent over
     * the Ethernet backbone to the central computer network side before a
     * run's first driving command (REQ-EE-023). Tagged in the high-priority
     * IEEE 802.1Q VLAN PCP class. Carries startup identity from the actuation
     * zone controller, the other zone controller, and on the zone route the
     * actuation ECU. Startup configuration metadata, no vehicle signal
     * (MAP-EE-TIMED-ACTUATION-ZONE-IDENTITY, MAP-EE-TIMED-OTHER-ZONE-IDENTITY).
     */
    item eeTimedCarriedIdentityFrame : EETimedNodeIdentityFrame;
  }

  /* ─── The ports: one item each, plus one item-less bus attachment ─── */

  port def EETimedBoundaryCommandIn {
    doc /*
     * Command boundary interface of the timed vehicle network (REQ-EE-012).
     * Receives each driving command as the driver-assistance increment's
     * mw::com event gives it to the central computer network side.
     */
    in item eeTimedDrivingCommand : DrivingCommandEventPayload;
  }

  port def EETimedBoundaryCompetingTrafficIn {
    doc /*
     * Competing-load boundary interface on the central computer network side
     * (REQ-EE-013, REQ-EE-015). Receives bulk-burst and steady non-safety
     * background Ethernet frames from external vehicle-domain applications.
     */
    in item eeTimedCompetingTraffic : EETimedBackgroundEthernetFrame;
  }

  port def EETimedCommandPacketOut {
    doc /*
     * High-priority driving-command IEEE 1722 packet leaving the central
     * computer onto the Ethernet backbone, or leaving the backbone toward the
     * actuation zone controller.
     */
    out item eeTimedCommandPacket : EETimedCommandPacket;
  }

  port def EETimedCommandPacketIn {
    doc /*
     * High-priority driving-command IEEE 1722 packet entering the Ethernet
     * backbone or the actuation zone controller.
     */
    in item eeTimedCommandPacket : EETimedCommandPacket;
  }

  port def EETimedCommandFrameOut {
    doc /*
     * Driving-command CAN FD frame leaving an element onto a CAN FD link, or
     * leaving that link toward the actuation ECU.
     */
    out item eeTimedCommandFrame : EETimedCommandFrame;
  }

  port def EETimedCommandFrameIn {
    doc /*
     * Driving-command CAN FD frame entering the actuation-zone CAN FD bus, the
     * direct CAN FD link or the actuation ECU.
     */
    in item eeTimedCommandFrame : EETimedCommandFrame;
  }

  port def EETimedBackgroundFrameOut {
    doc /*
     * Lower-priority competing background Ethernet frame leaving the central
     * computer onto the backbone. It also covers frames leaving the backbone
     * or the other zone controller.
     */
    out item eeTimedBackgroundFrame : EETimedBackgroundEthernetFrame;
  }

  port def EETimedBackgroundFrameIn {
    doc /*
     * Lower-priority competing background Ethernet frame entering the Ethernet
     * backbone, the other zone controller or the non-actuation destination.
     */
    in item eeTimedBackgroundFrame : EETimedBackgroundEthernetFrame;
  }

  port def EETimedEthernetClockSyncOut {
    doc /*
     * High-priority IEEE 802.1AS Ethernet clock-synchronization packet leaving
     * the central computer Grandmaster onto the Ethernet backbone, or leaving
     * the backbone toward a zone controller.
     */
    out item eeTimedEthernetClockSync : EETimedEthernetClockSyncPacket;
  }

  port def EETimedEthernetClockSyncIn {
    doc /*
     * High-priority IEEE 802.1AS Ethernet clock-synchronization packet
     * entering the Ethernet backbone or a zone controller.
     */
    in item eeTimedEthernetClockSync : EETimedEthernetClockSyncPacket;
  }

  port def EETimedCanClockSyncOut {
    doc /*
     * CanTSyn CAN FD clock-synchronization frame leaving a CAN Time Master
     * onto a CAN FD link, or leaving that link toward the actuation ECU.
     */
    out item eeTimedCanClockSync : EETimedCanClockSyncFrame;
  }

  port def EETimedCanClockSyncIn {
    doc /*
     * CanTSyn CAN FD clock-synchronization frame entering the actuation-zone
     * CAN FD bus, the direct CAN FD link or the actuation ECU.
     */
    in item eeTimedCanClockSync : EETimedCanClockSyncFrame;
  }

  port def EETimedNodeIdentityPacketOut {
    doc /*
     * Startup identity IEEE 1722 packet leaving either zone controller onto
     * the backbone. It also covers that packet leaving the backbone toward
     * the central computer (REQ-EE-023).
     */
    out item eeTimedNodeIdentityPacket : EETimedNodeIdentityPacket;
  }

  port def EETimedNodeIdentityPacketIn {
    doc /*
     * Startup identity IEEE 1722 packet entering the Ethernet backbone or the
     * central computer network side before the first driving command
     * (REQ-EE-023).
     */
    in item eeTimedNodeIdentityPacket : EETimedNodeIdentityPacket;
  }

  port def EETimedNodeIdentityFrameOut {
    doc /*
     * Startup identity CAN FD frame leaving the actuation ECU onto a CAN FD
     * link. It also covers that frame leaving a CAN FD link (REQ-EE-023).
     */
    out item eeTimedNodeIdentityFrame : EETimedNodeIdentityFrame;
  }

  port def EETimedNodeIdentityFrameIn {
    doc /*
     * Startup identity CAN FD frame entering a CAN FD link, the actuation zone
     * controller or the central computer network side (REQ-EE-023).
     */
    in item eeTimedNodeIdentityFrame : EETimedNodeIdentityFrame;
  }

  port def EETimedAppliedCommandOut {
    doc /*
     * Applied steering angle and acceleration, or stop response, leaving the
     * actuation ECU for the subject vehicle.
     */
    out item eeTimedAppliedCommand : EETimedActuationOutput;
  }

  port def EETimedAppliedCommandIn {
    doc /*
     * Applied steering angle and acceleration, or stop response, entering the
     * subject vehicle's steering, drive and brakes.
     */
    in item eeTimedAppliedCommand : EETimedActuationOutput;
  }

  port def EETimedNetworkAttachment {
    doc /*
     * Physical attachment between the other zone controller and its zone CAN
     * FD bus. Carries no driving command, no competing background traffic, no
     * clock synchronization and no startup identity item (REQ-EE-013).
     */
  }

  /* ─── The four active compute-node elements carrying the logical roles ─── */

  part def EETimedCentralComputerNetworkSide {
    doc /*
     * Carries eeTimedIdentityRecorder, eeTimedCommandCarrier,
     * eeTimedBackgroundCarrier and eeTimedClockSynchronizer on the central
     * computer. Takes each driving command at eeTimedDrivingCommandIn solely
     * from the Eclipse S-CORE path as a DrivingCommandEventPayload
     * (REQ-EE-012). Builds one EETimedCommandFrame unchanged without computing
     * any detection part anew (REQ-EE-020). Applies IEEE 802.1Q
     * strict-priority egress VLAN PCP tagging on its Ethernet backbone port.
     * High priority covers EETimedCommandPacket and
     * EETimedEthernetClockSyncPacket. Lower priority covers
     * EETimedBackgroundEthernetFrame taken at eeTimedCompetingBoundaryIn
     * (REQ-EE-011, REQ-EE-013, REQ-EE-015 to REQ-EE-017). On the direct route,
     * sends EETimedCommandFrame onto the direct CAN FD link. Acts as
     * IEEE 802.1AS Ethernet Grandmaster and direct CAN FD CanTSyn Time Master,
     * anchoring the timed vehicle network clock (REQ-EE-018). Before taking a
     * run's first driving command, collects startup identity reports from all
     * three remote compute nodes (REQ-EE-023). It writes the timed network
     * identity as a System 1 self-report that System 2 only reads. Its
     * software comes with the software realization
     * (gapEETimedNodeSoftwareOpen). On the bench, a node of the software
     * testbed stands in for it.
     */
    port eeTimedDrivingCommandIn : EETimedBoundaryCommandIn;
    port eeTimedCompetingBoundaryIn : EETimedBoundaryCompetingTrafficIn;
    port eeTimedBackbonePacketOut : EETimedCommandPacketOut;
    port eeTimedBackboneBackgroundOut : EETimedBackgroundFrameOut;
    port eeTimedBackboneClockSyncOut : EETimedEthernetClockSyncOut;
    port eeTimedDirectLinkFrameOut : EETimedCommandFrameOut;
    port eeTimedDirectLinkClockSyncOut : EETimedCanClockSyncOut;
    port eeTimedBackboneIdentityIn : EETimedNodeIdentityPacketIn;
    port eeTimedDirectLinkIdentityIn : EETimedNodeIdentityFrameIn;
  }

  part def EETimedActuationZoneController :> ComputeNode {
    doc /*
     * Carries eeTimedCommandCarrier and eeTimedClockSynchronizer on the
     * actuation-zone gateway between the Ethernet backbone and its zone CAN FD
     * bus (REQ-EE-011). Takes each high-priority EETimedCommandPacket from the
     * backbone, unpacks the carried EETimedCommandFrame onto its zone CAN FD
     * bus and repacks nothing (REQ-EE-014, REQ-EE-020). Computes no detection
     * part anew. Receives zero competing background Ethernet frames
     * (REQ-EE-013). Follows IEEE 802.1AS from the Ethernet backbone to hold
     * local clock offset within 5 ms in magnitude of wall-clock time
     * (REQ-EE-018). It also acts as zone CAN FD CanTSyn Time Master toward the
     * actuation ECU. Before the first driving command, it sends its own
     * startup identity frame inside a high-priority IEEE 1722 packet
     * (REQ-EE-023). On the zone route, it also sends the actuation ECU's
     * startup identity frame over the Ethernet backbone. Its typing as a
     * vehicle compute node of the execution environments claims no board, no
     * operating system and no qualification. Its software comes with the
     * software realization (gapEETimedNodeSoftwareOpen). On the bench, a node
     * of the software testbed stands in for it.
     */
    port eeTimedPacketIn : EETimedCommandPacketIn;
    port eeTimedClockSyncIn : EETimedEthernetClockSyncIn;
    port eeTimedFrameOut : EETimedCommandFrameOut;
    port eeTimedCanClockSyncOut : EETimedCanClockSyncOut;
    port eeTimedZoneBusIdentityIn : EETimedNodeIdentityFrameIn;
    port eeTimedBackboneIdentityOut : EETimedNodeIdentityPacketOut;
  }

  part def EETimedOtherZoneController :> ComputeNode {
    doc /*
     * Carries eeTimedBackgroundCarrier and eeTimedClockSynchronizer on the
     * non-actuation zone gateway (REQ-EE-011). Receives lower-priority
     * competing background Ethernet frames from the Ethernet backbone and
     * gives them to the non-actuation destination across the non-actuation
     * boundary interface (REQ-EE-013, REQ-EE-015). Receives zero driving
     * commands and exchanges zero items on its zone CAN FD bus attachment
     * (REQ-EE-013). Follows IEEE 802.1AS from the Ethernet backbone to hold
     * local clock offset within 5 ms in magnitude of wall-clock time
     * (REQ-EE-018). Before the first driving command, it sends its own
     * high-priority startup identity packet over the Ethernet backbone to the
     * central computer network side (REQ-EE-023). Its typing as a vehicle
     * compute node of the execution environments claims no board, no operating
     * system and no qualification. Its software comes with the software
     * realization (gapEETimedNodeSoftwareOpen). On the bench, a node of the
     * software testbed stands in for it.
     */
    port eeTimedBackgroundIn : EETimedBackgroundFrameIn;
    port eeTimedClockSyncIn : EETimedEthernetClockSyncIn;
    port eeTimedBackgroundOut : EETimedBackgroundFrameOut;
    port eeTimedBackboneIdentityOut : EETimedNodeIdentityPacketOut;
    port eeTimedZoneBusAttachment : EETimedNetworkAttachment;
  }

  part def EETimedActuationECU :> ComputeNode {
    doc /*
     * Carries eeTimedActuationEnd and eeTimedClockSynchronizer at the end of
     * both driving-command routes (REQ-EE-011). Takes each EETimedCommandFrame
     * from its zone CAN FD bus or the direct CAN FD link with identical bytes
     * on both routes (REQ-EE-014, REQ-EE-020). Receives zero competing
     * background traffic (REQ-EE-013). Follows CanTSyn on the active CAN FD
     * link to hold local clock offset relative to the central computer within
     * 5 ms of wall-clock time (REQ-EE-018). Judges each arriving frame by the
     * phase 5 term valid driving command without computing any detection part
     * anew (REQ-EE-019 to REQ-EE-021). It checks issue time against its local
     * node clock across [-5 ms, +100 ms] of simulation time. Applies each
     * valid command upon arrival check without queued delay while
     * valid-command absence stays within 200 ms. Holds only the last valid
     * steering angle and acceleration until stop-response onset, and gives
     * nothing before the first. Tracks valid-command absence on monotonic
     * elapsed local time independent of synchronized clock-offset steps. Once
     * more than 200 ms of simulation time pass with no valid command, it
     * starts the 4 m/s² stop response (REQ-EE-022). Before the first driving
     * command, sends its startup identity frame on the active route
     * (REQ-EE-023). Its typing as a vehicle compute node of the execution
     * environments claims no board, no operating system and no qualification.
     * Its software and actuator set-point conversion come with the software
     * realization (gapEETimedNodeSoftwareOpen). On the bench, a node of the
     * software testbed stands in for it.
     */
    port eeTimedZoneBusFrameIn : EETimedCommandFrameIn;
    port eeTimedDirectLinkFrameIn : EETimedCommandFrameIn;
    port eeTimedZoneBusClockSyncIn : EETimedCanClockSyncIn;
    port eeTimedDirectLinkClockSyncIn : EETimedCanClockSyncIn;
    port eeTimedAppliedCommandOut : EETimedAppliedCommandOut;
    port eeTimedZoneBusIdentityOut : EETimedNodeIdentityFrameOut;
    port eeTimedDirectLinkIdentityOut : EETimedNodeIdentityFrameOut;
  }

  /* ─── The central computer hosting the network side ─── */

  part def EETimedCentralComputer :> ComputeNode {
    doc /*
     * Central computer of the timed zonal vehicle network, declared once in
     * this E/E realization for INC-EE-002. Its typing as a vehicle compute
     * node of the execution environments claims no board, no operating system
     * and no qualification. No platform layer is claimed either. Only its
     * network side belongs inside the timed vehicle network boundary. Three
     * external central-computer parts stay outside this boundary: the command
     * source, Eclipse S-CORE path and background-traffic applications. Those
     * external software contexts enter in the software realization. All seven
     * network-facing ports bind directly to eeTimedNetworkSide. Its software
     * and runtime layers come with the software realization
     * (gapEETimedNodeSoftwareOpen). On the bench, a host of the software
     * testbed stands in for it.
     */
    port eeTimedBackbonePacketOut : EETimedCommandPacketOut;
    port eeTimedBackboneBackgroundOut : EETimedBackgroundFrameOut;
    port eeTimedBackboneClockSyncOut : EETimedEthernetClockSyncOut;
    port eeTimedDirectLinkFrameOut : EETimedCommandFrameOut;
    port eeTimedDirectLinkClockSyncOut : EETimedCanClockSyncOut;
    port eeTimedBackboneIdentityIn : EETimedNodeIdentityPacketIn;
    port eeTimedDirectLinkIdentityIn : EETimedNodeIdentityFrameIn;
    part eeTimedNetworkSide : EETimedCentralComputerNetworkSide;
    bind eeTimedBackbonePacketOut = eeTimedNetworkSide.eeTimedBackbonePacketOut;
    bind eeTimedBackboneBackgroundOut = eeTimedNetworkSide.eeTimedBackboneBackgroundOut;
    bind eeTimedBackboneClockSyncOut = eeTimedNetworkSide.eeTimedBackboneClockSyncOut;
    bind eeTimedDirectLinkFrameOut = eeTimedNetworkSide.eeTimedDirectLinkFrameOut;
    bind eeTimedDirectLinkClockSyncOut = eeTimedNetworkSide.eeTimedDirectLinkClockSyncOut;
    bind eeTimedBackboneIdentityIn = eeTimedNetworkSide.eeTimedBackboneIdentityIn;
    bind eeTimedDirectLinkIdentityIn = eeTimedNetworkSide.eeTimedDirectLinkIdentityIn;
  }

  /* ─── The four links: they carry frames, shape egress and compute nothing ─── */

  part def EETimedEthernetBackbone {
    doc /*
     * Ethernet backbone linking the central computer and both zone controllers
     * (REQ-EE-011). Enforces IEEE 802.1Q strict-priority egress queuing with
     * VLAN PCP classes (REQ-EE-015 to REQ-EE-018). High-priority command,
     * IEEE 802.1AS clock-sync and startup identity packets take priority ahead
     * of lower-priority competing background Ethernet frames. Sends command
     * packets solely to the actuation zone controller and competing background
     * frames solely to the other zone controller (REQ-EE-013). Carries
     * IEEE 802.1AS packets from the central computer to both zone controllers.
     * It also carries startup identity packets from both zone controllers back
     * to the central computer (REQ-EE-023). It computes nothing and alters no
     * driving-command part (REQ-EE-020). Receives no logical allocation; the
     * backbone signal mappings name it. On the bench, a virtual Ethernet link
     * and strict-priority queuing discipline stand in for it.
     */
    port eeTimedPacketIn : EETimedCommandPacketIn;
    port eeTimedPacketOut : EETimedCommandPacketOut;
    port eeTimedBackgroundIn : EETimedBackgroundFrameIn;
    port eeTimedBackgroundOut : EETimedBackgroundFrameOut;
    port eeTimedClockSyncIn : EETimedEthernetClockSyncIn;
    port eeTimedActuationZoneClockSyncOut : EETimedEthernetClockSyncOut;
    port eeTimedOtherZoneClockSyncOut : EETimedEthernetClockSyncOut;
    port eeTimedActuationZoneIdentityIn : EETimedNodeIdentityPacketIn;
    port eeTimedOtherZoneIdentityIn : EETimedNodeIdentityPacketIn;
    port eeTimedIdentityPacketOut : EETimedNodeIdentityPacketOut;
  }

  part def EETimedActuationZoneCANFDBus {
    doc /*
     * CAN FD bus of the actuation zone on the zone-controller route
     * (REQ-EE-011). Carries each EETimedCommandFrame and each
     * EETimedCanClockSyncFrame from the actuation zone controller to the
     * actuation ECU unchanged (REQ-EE-014, REQ-EE-018, REQ-EE-020). Before the
     * first driving command, carries the actuation ECU's startup identity
     * frame back to the actuation zone controller (REQ-EE-023). Carries zero
     * competing background traffic (REQ-EE-013). It computes nothing and
     * receives no logical allocation; signal mappings name it. On the bench, a
     * virtual CAN FD bus of the software testbed stands in for it.
     */
    port eeTimedFrameIn : EETimedCommandFrameIn;
    port eeTimedFrameOut : EETimedCommandFrameOut;
    port eeTimedClockSyncIn : EETimedCanClockSyncIn;
    port eeTimedClockSyncOut : EETimedCanClockSyncOut;
    port eeTimedIdentityFrameIn : EETimedNodeIdentityFrameIn;
    port eeTimedIdentityFrameOut : EETimedNodeIdentityFrameOut;
  }

  part def EETimedOtherZoneCANFDBus {
    doc /*
     * CAN FD bus of the non-actuation zone in the four-node zonal topology
     * (REQ-EE-011). Neither driving-command route nor competing background
     * Ethernet traffic crosses it (REQ-EE-013). Carries no vehicle-network
     * item, computes nothing and receives no logical allocation. On the bench,
     * a virtual CAN FD bus of the software testbed stands in for it.
     */
    port eeTimedZoneControllerAttachment : EETimedNetworkAttachment;
  }

  part def EETimedDirectCANFDLink {
    doc /*
     * Direct CAN FD link joining the central computer to the actuation ECU
     * while bypassing the Ethernet backbone and both zone controllers
     * (REQ-EE-011). Carries each EETimedCommandFrame and direct
     * EETimedCanClockSyncFrame unchanged under concurrent backbone load
     * (REQ-EE-014, REQ-EE-018, REQ-EE-020). Before the first driving command
     * on the direct route, carries the actuation ECU's startup identity frame
     * back to the central computer network side (REQ-EE-023). Carries zero
     * competing background traffic (REQ-EE-013). It computes nothing and
     * receives no logical allocation; signal mappings name it. On the bench, a
     * virtual CAN FD link of the software testbed stands in for it.
     */
    port eeTimedFrameIn : EETimedCommandFrameIn;
    port eeTimedFrameOut : EETimedCommandFrameOut;
    port eeTimedClockSyncIn : EETimedCanClockSyncIn;
    port eeTimedClockSyncOut : EETimedCanClockSyncOut;
    port eeTimedIdentityFrameIn : EETimedNodeIdentityFrameIn;
    port eeTimedIdentityFrameOut : EETimedNodeIdentityFrameOut;
  }

  /* ─── External System 1 context sinks ─── */

  part def EETimedActuatedVehicle {
    doc /*
     * Subject vehicle driven by the actuation ECU, modeled as System 1
     * context. Its steering, drive and brakes take only the applied command or
     * stop response and send zero sensor feedback back
     * (eeTimingSensorFeedbackOutOfScope). Carries no logical element of the
     * timed vehicle network. On the bench, the virtual vehicle of the software
     * testbed stands in for it.
     */
    port eeTimedAppliedCommandIn : EETimedAppliedCommandIn;
  }

  part def EETimedNonActuationDestinationContext {
    doc /*
     * External non-actuation destination outside the timed vehicle network,
     * modeled as System 1 context. Takes only carried competing non-safety
     * background Ethernet frames from the other zone controller across the
     * non-actuation boundary interface and sends nothing back (REQ-EE-013,
     * REQ-EE-015). Carries no logical element of the timed vehicle network. On
     * the bench, a background sink of the software testbed stands in for it.
     */
    port eeTimedBackgroundIn : EETimedBackgroundFrameIn;
  }

  /* ─── The timed vehicle network physical E/E system ─── */

  #PhysicalEERealization part def EETimedVehicleNetworkPhysicalSystem {
    doc /*
     * Physical E/E realization of the timed zonal vehicle network in the
     * four-node zonal topology (REQ-EE-011), with two external System 1
     * context sinks. Four active compute nodes sit inside: the central
     * computer with its network side, both zone controllers and the actuation
     * ECU. Four links join them: the Ethernet backbone, two zone CAN FD buses
     * and the direct CAN FD link. IEEE 802.1Q strict-priority VLAN PCP queuing
     * governs backbone and node egress interfaces. High-priority classes carry
     * command and clock-sync packets ahead of lower-priority competing
     * background Ethernet frames. IEEE 802.1AS on Ethernet and CanTSyn on CAN
     * FD synchronize local node clocks across all four compute nodes. Strict
     * port and connection separation confines driving commands to the active
     * route and competing background traffic to the background path
     * (REQ-EE-013). Startup identity readback crosses existing links from all
     * three remote compute nodes before the first driving command
     * (REQ-EE-023). Nothing returns from the vehicle or non-actuation
     * destination, and the other zone CAN FD bus carries no item. Carries
     * REQ-EE-011 and REQ-EE-013 by explicit dependencies. No part here stands
     * for an element of the bench.
     */
    part eeTimedCentralComputer : EETimedCentralComputer;
    part eeTimedEthernetBackbone : EETimedEthernetBackbone;
    part eeTimedActuationZoneController : EETimedActuationZoneController;
    part eeTimedOtherZoneController : EETimedOtherZoneController;
    part eeTimedActuationZoneCANFDBus : EETimedActuationZoneCANFDBus;
    part eeTimedOtherZoneCANFDBus : EETimedOtherZoneCANFDBus;
    part eeTimedDirectCANFDLink : EETimedDirectCANFDLink;
    part eeTimedActuationECU : EETimedActuationECU;
    ref part eeTimedActuatedVehicle : EETimedActuatedVehicle;
    ref part eeTimedNonActuationDestination : EETimedNonActuationDestinationContext;

    // Zone-controller driving-command route.
    connection eeTimedBackbonePacketFromCentralComputer
      connect eeTimedCentralComputer.eeTimedBackbonePacketOut to eeTimedEthernetBackbone.eeTimedPacketIn;
    connection eeTimedBackbonePacketToActuationZone
      connect eeTimedEthernetBackbone.eeTimedPacketOut to eeTimedActuationZoneController.eeTimedPacketIn;
    connection eeTimedZoneBusFrameFromZoneController
      connect eeTimedActuationZoneController.eeTimedFrameOut to eeTimedActuationZoneCANFDBus.eeTimedFrameIn;
    connection eeTimedZoneBusFrameToActuationECU
      connect eeTimedActuationZoneCANFDBus.eeTimedFrameOut to eeTimedActuationECU.eeTimedZoneBusFrameIn;

    // Direct driving-command route bypassing backbone and zone controllers.
    connection eeTimedDirectLinkFrameFromCentralComputer
      connect eeTimedCentralComputer.eeTimedDirectLinkFrameOut to eeTimedDirectCANFDLink.eeTimedFrameIn;
    connection eeTimedDirectLinkFrameToActuationECU
      connect eeTimedDirectCANFDLink.eeTimedFrameOut to eeTimedActuationECU.eeTimedDirectLinkFrameIn;

    // Competing background traffic path confined away from actuation elements.
    connection eeTimedBackboneBackgroundFromCentralComputer
      connect eeTimedCentralComputer.eeTimedBackboneBackgroundOut to eeTimedEthernetBackbone.eeTimedBackgroundIn;
    connection eeTimedBackboneBackgroundToOtherZone
      connect eeTimedEthernetBackbone.eeTimedBackgroundOut to eeTimedOtherZoneController.eeTimedBackgroundIn;
    connection eeTimedBackgroundToNonActuationDestination
      connect eeTimedOtherZoneController.eeTimedBackgroundOut to eeTimedNonActuationDestination.eeTimedBackgroundIn;

    // Node clock synchronization across all four compute nodes (IEEE 802.1AS and CanTSyn).
    connection eeTimedBackboneClockSyncFromCentralComputer
      connect eeTimedCentralComputer.eeTimedBackboneClockSyncOut to eeTimedEthernetBackbone.eeTimedClockSyncIn;
    connection eeTimedBackboneClockSyncToActuationZone
      connect eeTimedEthernetBackbone.eeTimedActuationZoneClockSyncOut to eeTimedActuationZoneController.eeTimedClockSyncIn;
    connection eeTimedBackboneClockSyncToOtherZone
      connect eeTimedEthernetBackbone.eeTimedOtherZoneClockSyncOut to eeTimedOtherZoneController.eeTimedClockSyncIn;
    connection eeTimedZoneBusClockSyncFromZoneController
      connect eeTimedActuationZoneController.eeTimedCanClockSyncOut to eeTimedActuationZoneCANFDBus.eeTimedClockSyncIn;
    connection eeTimedZoneBusClockSyncToActuationECU
      connect eeTimedActuationZoneCANFDBus.eeTimedClockSyncOut to eeTimedActuationECU.eeTimedZoneBusClockSyncIn;
    connection eeTimedDirectLinkClockSyncFromCentralComputer
      connect eeTimedCentralComputer.eeTimedDirectLinkClockSyncOut to eeTimedDirectCANFDLink.eeTimedClockSyncIn;
    connection eeTimedDirectLinkClockSyncToActuationECU
      connect eeTimedDirectCANFDLink.eeTimedClockSyncOut to eeTimedActuationECU.eeTimedDirectLinkClockSyncIn;

    // Startup identity readback across all three remote compute nodes before the first command (REQ-EE-023).
    connection eeTimedZoneBusIdentityFromActuationECU
      connect eeTimedActuationECU.eeTimedZoneBusIdentityOut to eeTimedActuationZoneCANFDBus.eeTimedIdentityFrameIn;
    connection eeTimedZoneBusIdentityToZoneController
      connect eeTimedActuationZoneCANFDBus.eeTimedIdentityFrameOut to eeTimedActuationZoneController.eeTimedZoneBusIdentityIn;
    connection eeTimedBackboneIdentityFromActuationZone
      connect eeTimedActuationZoneController.eeTimedBackboneIdentityOut to eeTimedEthernetBackbone.eeTimedActuationZoneIdentityIn;
    connection eeTimedBackboneIdentityFromOtherZone
      connect eeTimedOtherZoneController.eeTimedBackboneIdentityOut to eeTimedEthernetBackbone.eeTimedOtherZoneIdentityIn;
    connection eeTimedBackboneIdentityToCentralComputer
      connect eeTimedEthernetBackbone.eeTimedIdentityPacketOut to eeTimedCentralComputer.eeTimedBackboneIdentityIn;
    connection eeTimedDirectLinkIdentityFromActuationECU
      connect eeTimedActuationECU.eeTimedDirectLinkIdentityOut to eeTimedDirectCANFDLink.eeTimedIdentityFrameIn;
    connection eeTimedDirectLinkIdentityToCentralComputer
      connect eeTimedDirectCANFDLink.eeTimedIdentityFrameOut to eeTimedCentralComputer.eeTimedDirectLinkIdentityIn;

    // Applied actuation command to the subject vehicle.
    connection eeTimedAppliedCommandToVehicle
      connect eeTimedActuationECU.eeTimedAppliedCommandOut to eeTimedActuatedVehicle.eeTimedAppliedCommandIn;

    // Other zone CAN FD bus attachment carrying no item.
    connection eeTimedOtherZoneBusOnZoneController
      connect eeTimedOtherZoneController.eeTimedZoneBusAttachment to eeTimedOtherZoneCANFDBus.eeTimedZoneControllerAttachment;
  }

  part eeTimedVehicleNetworkPhysicalSystem : EETimedVehicleNetworkPhysicalSystem {
    doc /*
     * Timed vehicle network as the Phase 8 views draw it: the single usage of
     * EETimedVehicleNetworkPhysicalSystem. Depicts the physical realization of
     * the operational context's timedVehicleNetwork and binds to nothing.
     */
  }

  /* ─── Logical-to-physical allocations (allocatedTo) ─── */

  allocation eeTimedRecorderToNetworkSide
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedIdentityRecorder
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide;
  allocation eeTimedCommandCarrierToNetworkSide
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide;
  allocation eeTimedCommandCarrierToActuationZone
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneController;
  allocation eeTimedBackgroundCarrierToNetworkSide
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide;
  allocation eeTimedBackgroundCarrierToOtherZone
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneController;
  allocation eeTimedClockSyncToNetworkSide
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide;
  allocation eeTimedClockSyncToActuationZone
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneController;
  allocation eeTimedClockSyncToOtherZone
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneController;
  allocation eeTimedClockSyncToActuationECU
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU;
  allocation eeTimedActuationEndToActuationECU
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedActuationEnd
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU;

  /* ─── Structural requirements and baseline lineage carried by dependency ─── */

  dependency eeTimedPhysicalSystemCarriesTopologyAndTimingElements
    from EETimedVehicleNetworkPhysicalSystem to reqTimedTopologyExtendsZonalRoutes;
  dependency eeTimedPhysicalSystemCarriesPathIsolation
    from EETimedVehicleNetworkPhysicalSystem to reqIsolateActiveRouteAndBackgroundPath;
  dependency eeTimedPhysicalSystemBuildsOnINC001Baseline
    from EETimedVehicleNetworkPhysicalSystem to asmEETimingBuildsOnINC001Baseline;

  /* ─── Signal mappings: complete coverage of all ten logical-to-physical pairs ─── */

  allocation eeTimedScoreCommandMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedCentralComputer.eeTimedNetworkSide.eeTimedDrivingCommandIn {
    item <'MAP-EE-TIMED-SCORE-COMMAND'> eeTimedScoreCommandMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Driving command entering the central computer network side from the
       * Eclipse S-CORE mw::com event at the command boundary interface
       * (REQ-EE-012). Keeps the driver-assistance payload unchanged.
       */
      attribute :>> semanticSource = "driving command typed at the port by DrivingCommandEventPayload; steeringAngle and acceleration map to DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; issueTime, sequenceCount and checkValue are protocol fields, no vehicle signal";
      attribute :>> softwareContractArtifact = "Eclipse S-CORE mw::com driving-command event taken at the central computer command boundary interface, candidate";
      attribute :>> softwareContractMessage = "DrivingCommandEventPayload, one event per driving command, candidate";
      attribute :>> softwareContractField = "steeringAngle, acceleration, issueTime, sequenceCount, checkValue, exact";
      attribute :>> dataTypeAndUnit = "steeringAngle in degrees, positive left; acceleration in m/s², negative decelerate; issueTime in seconds on vehicle shared time base (simulation time on the bench); sequenceCount unsigned 32-bit from 1; checkValue CRC-32";
      attribute :>> timingQualityAndState = "driving commands at 100 ms source cadence; network side records take time for the 20 ms carriage-delay bound (REQ-EE-016); on the bench, host wall-clock and simulation time stand in at 1:1";
      attribute :>> transformationRule = "none: network side packs all five parts unchanged into EETimedCommandFrame without recomputing any detection part (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "realize mw::com command intake in the software realization and bring REQ-EE-012 and REQ-EE-016 verification cases to evidence of record; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gap gapEETimedNodeSoftwareOpen and framing assumption asmEETimingBuildsOnINC001Baseline";
    }
  }

  allocation eeTimedZoneRoutePacketMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedCentralComputer.eeTimedNetworkSide.eeTimedBackbonePacketOut {
    item <'MAP-EE-TIMED-ZONE-ROUTE-PACKET'> eeTimedZoneRoutePacketMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * High-priority IEEE 1722 command packet leaving the central computer
       * network side onto the Ethernet backbone toward the actuation zone
       * controller (REQ-EE-013, REQ-EE-014, REQ-EE-016, REQ-EE-017).
       */
      attribute :>> semanticSource = "EETimedCommandFrame held unchanged inside EETimedCommandPacket in the high-priority IEEE 802.1Q VLAN PCP class: a vehicle-network packet, no vehicle signal; carried steeringAngle and acceleration keep their DE4SDV_VSS_Extensions typing";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: command frame layout, IEEE 1722 stream and IEEE 802.1Q high-priority VLAN PCP class on Ethernet backbone, candidate";
      attribute :>> softwareContractMessage = "EETimedCommandPacket holding one EETimedCommandFrame per driving command on the zone-controller route, candidate";
      attribute :>> softwareContractField = "eeTimedCarriedFrame with all five command parts and two VSS signal values, exact; outer IEEE 1722 and VLAN PCP headers set by configuration";
      attribute :>> dataTypeAndUnit = "frame bytes unchanged from network-side build; VLAN PCP integer priority class";
      attribute :>> timingQualityAndState = "one packet per driving command at 100 ms cadence in strict-priority high queue; contributes to 20 ms ceiling (REQ-EE-016) and 5 ms spread (REQ-EE-017)";
      attribute :>> transformationRule = "encapsulates EETimedCommandFrame into IEEE 1722 with high-priority VLAN PCP tag; backbone computes nothing and alters no detection part (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind frame layout and IEEE 802.1Q PCP configuration in implementation and bring REQ-EE-013, REQ-EE-014, REQ-EE-016 and REQ-EE-017 cases to evidence of record; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedDirectLinkFrameMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedCentralComputer.eeTimedNetworkSide.eeTimedDirectLinkFrameOut {
    item <'MAP-EE-TIMED-DIRECT-LINK-FRAME'> eeTimedDirectLinkFrameMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Driving-command CAN FD frame leaving the central computer network side
       * over the direct CAN FD link to the actuation ECU (REQ-EE-013,
       * REQ-EE-014, REQ-EE-016, REQ-EE-017).
       */
      attribute :>> semanticSource = "EETimedCommandFrame typed at port; eeTimedSteeringAngleSignal and eeTimedAccelerationSignal are DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; issueTime, sequenceCount and checkValue are protocol fields, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: command CAN FD frame layout on the direct CAN FD link, candidate";
      attribute :>> softwareContractMessage = "EETimedCommandFrame, one CAN FD frame per driving command on the direct route, candidate";
      attribute :>> softwareContractField = "steeringAngle, acceleration, issueTime, sequenceCount, checkValue, eeTimedSteeringAngleSignal, eeTimedAccelerationSignal, exact";
      attribute :>> dataTypeAndUnit = "eeTimedSteeringAngleSignal in degrees; eeTimedAccelerationSignal in m/s²; protocol detection parts unchanged from command intake";
      attribute :>> timingQualityAndState = "one CAN FD frame per driving command at 100 ms cadence bypassing backbone and zone controllers; within 20 ms ceiling and 5 ms spread";
      attribute :>> transformationRule = "maps steeringAngle and acceleration directly to VSS attributes and sends all five parts unchanged; direct link computes nothing (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind direct-link frame layout in implementation and bring REQ-EE-013, REQ-EE-014, REQ-EE-016 and REQ-EE-017 cases to evidence of record; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedZoneBusFrameMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedActuationZoneController.eeTimedFrameOut {
    item <'MAP-EE-TIMED-ZONE-BUS-FRAME'> eeTimedZoneBusFrameMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Driving-command CAN FD frame unpacked verbatim from IEEE 1722 onto the
       * actuation-zone CAN FD bus by the actuation zone controller (REQ-EE-014,
       * REQ-EE-020).
       */
      attribute :>> semanticSource = "EETimedCommandFrame typed at port; eeTimedSteeringAngleSignal and eeTimedAccelerationSignal are DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; issueTime, sequenceCount and checkValue are protocol fields, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: actuation-zone CAN FD frame layout and zone-controller routing entry, candidate";
      attribute :>> softwareContractMessage = "EETimedCommandFrame, one CAN FD frame per received EETimedCommandPacket, candidate";
      attribute :>> softwareContractField = "all five command parts and both VSS signal values unchanged from packet payload, exact";
      attribute :>> dataTypeAndUnit = "eeTimedSteeringAngleSignal in degrees; eeTimedAccelerationSignal in m/s²; protocol detection parts unchanged";
      attribute :>> timingQualityAndState = "one CAN FD frame per packet reaching the actuation zone controller; zone bus computes nothing";
      attribute :>> transformationRule = "zone controller unpacks eeTimedCarriedFrame onto actuation-zone CAN FD bus without repacking or recomputing any detection part (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind zone routing entry and realize zone unpack handling in the software of the actuation zone controller, then verify REQ-EE-014 and REQ-EE-020; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedActuationZoneIdentityPacketMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedActuationZoneController.eeTimedBackboneIdentityOut {
    item <'MAP-EE-TIMED-ACTUATION-ZONE-IDENTITY'> eeTimedActuationZoneIdentityPacketMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Startup identity IEEE 1722 packet sent by the actuation zone controller
       * onto the Ethernet backbone before the first driving command
       * (REQ-EE-023).
       */
      attribute :>> semanticSource = "startup identity frame of the actuation zone controller and, on the zone route, that of the actuation ECU held in EETimedNodeIdentityPacket for REQ-EE-023: startup metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: startup identity IEEE 1722 stream on Ethernet backbone, candidate";
      attribute :>> softwareContractMessage = "EETimedNodeIdentityPacket carrying one EETimedNodeIdentityFrame at startup before the first command, candidate";
      attribute :>> softwareContractField = "eeTimedCarriedIdentityFrame unchanged, exact";
      attribute :>> dataTypeAndUnit = "startup identity fields and hexadecimal SHA-256 digests, no vehicle signal unit";
      attribute :>> timingQualityAndState = "once per run at startup in high-priority VLAN PCP class before the first driving command";
      attribute :>> transformationRule = "encapsulates own and zone-route actuation ECU startup identity frames into IEEE 1722 packets unchanged";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "realize startup identity reporting in the software of the actuation zone controller and verify REQ-EE-023; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedCompetingTrafficBoundaryMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedCentralComputer.eeTimedNetworkSide.eeTimedCompetingBoundaryIn {
    item <'MAP-EE-TIMED-COMPETING-BOUNDARY'> eeTimedCompetingTrafficBoundaryMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Competing non-safety background Ethernet frames entering the central
       * computer network side at the competing-load boundary interface
       * (REQ-EE-013, REQ-EE-015).
       */
      attribute :>> semanticSource = "competing non-safety bulk-burst and steady Ethernet frames typed by EETimedBackgroundEthernetFrame: non-actuation background payload, no vehicle signal";
      attribute :>> softwareContractArtifact = "competing-load boundary Ethernet interface on central computer network side and background traffic-class configuration, candidate";
      attribute :>> softwareContractMessage = "EETimedBackgroundEthernetFrame, bulk-burst and steady non-safety flows, candidate";
      attribute :>> softwareContractField = "Ethernet payload bytes and lower-priority class marker, candidate";
      attribute :>> dataTypeAndUnit = "octet stream and byte counts for the 80% carriage criterion (REQ-EE-015), no vehicle signal unit";
      attribute :>> timingQualityAndState = "continuous steady and periodic bulk-burst load offered across the run alongside the 10 Hz driving-command stream";
      attribute :>> transformationRule = "tags offered background frames in lower-priority IEEE 802.1Q VLAN PCP class and directs them solely onto the background path (REQ-EE-013)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "realize competing-load ingress handling in software realization and verify REQ-EE-013 and REQ-EE-015; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedBackboneBackgroundMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedCentralComputer.eeTimedNetworkSide.eeTimedBackboneBackgroundOut {
    item <'MAP-EE-TIMED-BACKBONE-BACKGROUND'> eeTimedBackboneBackgroundMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Lower-priority competing background Ethernet frames leaving the central
       * computer network side onto the Ethernet backbone solely toward the
       * other zone controller (REQ-EE-013, REQ-EE-015).
       */
      attribute :>> semanticSource = "EETimedBackgroundEthernetFrame tagged in lower-priority IEEE 802.1Q VLAN PCP class on Ethernet backbone: non-actuation background traffic, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: IEEE 802.1Q lower-priority VLAN PCP class and background destination address on Ethernet backbone, candidate";
      attribute :>> softwareContractMessage = "EETimedBackgroundEthernetFrame, bulk-burst and steady flows on the background path, candidate";
      attribute :>> softwareContractField = "VLAN PCP tag, non-actuation destination address and background payload bytes, candidate";
      attribute :>> dataTypeAndUnit = "octet stream, byte counts and integer VLAN PCP value, no vehicle signal unit";
      attribute :>> timingQualityAndState = "scheduled in strict-priority lower queue behind command and clock-sync traffic while carrying at least 80% of offered bytes without backbone link loss (REQ-EE-015)";
      attribute :>> transformationRule = "backbone sends lower-priority frames strictly to the other zone controller with zero path to actuation elements (REQ-EE-013)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind IEEE 802.1Q traffic-class configuration and verify REQ-EE-013 and REQ-EE-015; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedOtherZoneBackgroundOutMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedOtherZoneController.eeTimedBackgroundOut {
    item <'MAP-EE-TIMED-NON-ACTUATION-OUT'> eeTimedOtherZoneBackgroundOutMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Carried competing background Ethernet frames leaving the other zone
       * controller across the non-actuation boundary interface to the
       * non-actuation destination (REQ-EE-013, REQ-EE-015).
       */
      attribute :>> semanticSource = "carried EETimedBackgroundEthernetFrame leaving across the non-actuation boundary interface: non-actuation background traffic, no vehicle signal";
      attribute :>> softwareContractArtifact = "non-actuation boundary Ethernet interface on the other zone controller, candidate";
      attribute :>> softwareContractMessage = "EETimedBackgroundEthernetFrame received from backbone and given to non-actuation destination, candidate";
      attribute :>> softwareContractField = "carried background payload bytes, candidate";
      attribute :>> dataTypeAndUnit = "octet stream and carried byte count for the 80% criterion (REQ-EE-015), no vehicle signal unit";
      attribute :>> timingQualityAndState = "at least 80% of offered background bytes carried in every run without Ethernet backbone link loss (REQ-EE-015); zero flow returns";
      attribute :>> transformationRule = "hands received background Ethernet frames straight to non-actuation destination without entering the other zone CAN FD bus or actuation path (REQ-EE-013)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "realize other-zone background sink egress in software realization and verify REQ-EE-013 and REQ-EE-015; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gap gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedOtherZoneIdentityPacketMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedOtherZoneController.eeTimedBackboneIdentityOut {
    item <'MAP-EE-TIMED-OTHER-ZONE-IDENTITY'> eeTimedOtherZoneIdentityPacketMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Startup identity IEEE 1722 packet sent by the other zone controller
       * onto the Ethernet backbone before the first driving command
       * (REQ-EE-023).
       */
      attribute :>> semanticSource = "startup identity frame of the other zone controller held in EETimedNodeIdentityPacket for REQ-EE-023: startup build, background-path and clock-sync metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: startup identity IEEE 1722 stream from the other zone controller, candidate";
      attribute :>> softwareContractMessage = "EETimedNodeIdentityPacket carrying one EETimedNodeIdentityFrame at startup before the first command, candidate";
      attribute :>> softwareContractField = "eeTimedCarriedIdentityFrame unchanged, exact";
      attribute :>> dataTypeAndUnit = "startup identity fields and hexadecimal SHA-256 digests, no vehicle signal unit";
      attribute :>> timingQualityAndState = "once per run at startup in high-priority VLAN PCP class before the first driving command";
      attribute :>> transformationRule = "encapsulates the other zone controller's local build and configuration identity unchanged";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "realize startup identity reporting in the software of the other zone controller and verify REQ-EE-023; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedBackboneClockSyncMasterMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedCentralComputer.eeTimedNetworkSide.eeTimedBackboneClockSyncOut {
    item <'MAP-EE-TIMED-GPTP-MASTER'> eeTimedBackboneClockSyncMasterMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * IEEE 802.1AS (gPTP) Sync and Follow-Up packets sent from the central
       * computer Grandmaster over the Ethernet backbone to both zone
       * controllers (REQ-EE-011, REQ-EE-018).
       */
      attribute :>> semanticSource = "IEEE 802.1AS gPTP Sync and Follow-Up time-synchronization packet typed by EETimedEthernetClockSyncPacket: protocol clock metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network clock-synchronization configuration by role: IEEE 802.1AS Grandmaster profile and high-priority VLAN PCP class on Ethernet backbone, candidate";
      attribute :>> softwareContractMessage = "EETimedEthernetClockSyncPacket, periodic Sync and Follow-Up messages, candidate";
      attribute :>> softwareContractField = "domain number, sequence identifier, precise origin timestamp and correction field, candidate";
      attribute :>> dataTypeAndUnit = "seconds and nanoseconds on vehicle shared time base; on the bench, anchored to simulation time advancing at 1:1 with host wall-clock time";
      attribute :>> timingQualityAndState = "periodic sync cadence in high-priority VLAN PCP class supporting the 5 ms wall-clock offset bound (REQ-EE-018)";
      attribute :>> transformationRule = "central computer Grandmaster emits local node clock origin timestamps unchanged; backbone sends copies to both zone controllers";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind IEEE 802.1AS configuration and realize Ethernet Grandmaster handling in the software of the central computer network side, then verify REQ-EE-018; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedDirectCanClockSyncMasterMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedCentralComputer.eeTimedNetworkSide.eeTimedDirectLinkClockSyncOut {
    item <'MAP-EE-TIMED-DIRECT-CANTSYN'> eeTimedDirectCanClockSyncMasterMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * CanTSyn Sync and Follow-Up CAN FD frames sent from the central
       * computer Time Master over the direct CAN FD link (REQ-EE-011,
       * REQ-EE-018).
       */
      attribute :>> semanticSource = "AUTOSAR-style CanTSyn Sync and Follow-Up CAN FD frame typed by EETimedCanClockSyncFrame: protocol clock metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network clock-synchronization configuration by role: CanTSyn Time Master frame layout on the direct CAN FD link, candidate";
      attribute :>> softwareContractMessage = "EETimedCanClockSyncFrame, periodic Sync and Follow-Up CAN FD frames on the direct route, candidate";
      attribute :>> softwareContractField = "time domain, sequence counter, seconds part and nanoseconds part, candidate";
      attribute :>> dataTypeAndUnit = "seconds and nanoseconds on vehicle shared time base; on the bench, anchored to simulation time at 1:1 with wall-clock time";
      attribute :>> timingQualityAndState = "periodic sync cadence over the direct CAN FD link holding actuation ECU clock offset within 5 ms in magnitude of wall-clock time (REQ-EE-018)";
      attribute :>> transformationRule = "central computer emits local node clock Sync and Follow-Up frames unchanged; direct link computes nothing";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind direct CanTSyn configuration and realize direct Time Master in software realization, then verify REQ-EE-018; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedActuationZoneClockSyncFollowerMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedActuationZoneController.eeTimedClockSyncIn {
    item <'MAP-EE-TIMED-ACTUATION-ZONE-GPTP'> eeTimedActuationZoneClockSyncFollowerMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * IEEE 802.1AS (gPTP) Sync and Follow-Up packets received by the
       * actuation zone controller from the Ethernet backbone (REQ-EE-011,
       * REQ-EE-018).
       */
      attribute :>> semanticSource = "IEEE 802.1AS gPTP packet entering the actuation zone controller typed by EETimedEthernetClockSyncPacket: protocol clock metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network clock-synchronization configuration by role: IEEE 802.1AS follower profile on actuation zone controller, candidate";
      attribute :>> softwareContractMessage = "EETimedEthernetClockSyncPacket received from Ethernet backbone, candidate";
      attribute :>> softwareContractField = "domain number, sequence identifier, precise origin timestamp and correction field, candidate";
      attribute :>> dataTypeAndUnit = "seconds and nanoseconds on vehicle shared time base";
      attribute :>> timingQualityAndState = "holds actuation zone controller local clock offset within 5 ms in magnitude of wall-clock time outside SC-EE-010, link loss, 300 ms delay or SC-EE-011 offset injection (REQ-EE-018)";
      attribute :>> transformationRule = "actuation zone controller updates its local clock discipline from received gPTP timestamps and never alters driving-command issueTime (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "realize IEEE 802.1AS follower discipline in the software of the actuation zone controller and verify REQ-EE-018; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedZoneBusCanClockSyncMasterMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedActuationZoneController.eeTimedCanClockSyncOut {
    item <'MAP-EE-TIMED-ZONE-CANTSYN'> eeTimedZoneBusCanClockSyncMasterMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * CanTSyn Sync and Follow-Up CAN FD frames sent from the actuation zone
       * controller over its zone CAN FD bus (REQ-EE-011, REQ-EE-018).
       */
      attribute :>> semanticSource = "AUTOSAR-style CanTSyn Sync and Follow-Up CAN FD frame typed by EETimedCanClockSyncFrame: protocol clock metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network clock-synchronization configuration by role: CanTSyn Time Master frame layout on actuation-zone CAN FD bus, candidate";
      attribute :>> softwareContractMessage = "EETimedCanClockSyncFrame, periodic Sync and Follow-Up CAN FD frames on zone-controller route, candidate";
      attribute :>> softwareContractField = "time domain, sequence counter, seconds part and nanoseconds part, candidate";
      attribute :>> dataTypeAndUnit = "seconds and nanoseconds derived from the actuation zone controller's gPTP-disciplined local clock";
      attribute :>> timingQualityAndState = "periodic sync cadence over zone CAN FD bus supporting the 5 ms wall-clock offset bound at the actuation ECU (REQ-EE-018)";
      attribute :>> transformationRule = "zone controller translates its gPTP-disciplined local time into CanTSyn Sync and Follow-Up frames independently of driving commands";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind zone CanTSyn configuration and realize zone CAN Time Master in software realization, then verify REQ-EE-018; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedOtherZoneClockSyncFollowerMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedOtherZoneController.eeTimedClockSyncIn {
    item <'MAP-EE-TIMED-OTHER-ZONE-GPTP'> eeTimedOtherZoneClockSyncFollowerMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * IEEE 802.1AS (gPTP) Sync and Follow-Up packets received by the other
       * zone controller from the Ethernet backbone (REQ-EE-011, REQ-EE-018).
       */
      attribute :>> semanticSource = "IEEE 802.1AS gPTP packet entering the other zone controller typed by EETimedEthernetClockSyncPacket: protocol clock metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network clock-synchronization configuration by role: IEEE 802.1AS follower profile on other zone controller, candidate";
      attribute :>> softwareContractMessage = "EETimedEthernetClockSyncPacket received from Ethernet backbone, candidate";
      attribute :>> softwareContractField = "domain number, sequence identifier, precise origin timestamp and correction field, candidate";
      attribute :>> dataTypeAndUnit = "seconds and nanoseconds on vehicle shared time base";
      attribute :>> timingQualityAndState = "holds other zone controller local clock offset within 5 ms in magnitude of wall-clock time outside SC-EE-010, link loss, 300 ms delay or SC-EE-011 offset injection (REQ-EE-018)";
      attribute :>> transformationRule = "other zone controller updates its local clock discipline from received gPTP timestamps; touches zero driving commands (REQ-EE-013)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "realize IEEE 802.1AS follower discipline in the software of the other zone controller and verify REQ-EE-018; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedActuationECUClockSyncFollowerMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU {
    item <'MAP-EE-TIMED-ACTUATION-CANTSYN'> eeTimedActuationECUClockSyncFollowerMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * CanTSyn Sync and Follow-Up frames received by the actuation ECU on its
       * zone bus or direct link. Targets the element because two ports receive
       * sync frames.
       */
      attribute :>> semanticSource = "AUTOSAR-style CanTSyn Sync and Follow-Up CAN FD frame entering the actuation ECU at eeTimedZoneBusClockSyncIn or eeTimedDirectLinkClockSyncIn: protocol clock metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network clock-synchronization configuration by role: CanTSyn follower profile on actuation ECU, candidate";
      attribute :>> softwareContractMessage = "EETimedCanClockSyncFrame received on the active CAN FD link, candidate";
      attribute :>> softwareContractField = "time domain, sequence counter, seconds part and nanoseconds part, candidate";
      attribute :>> dataTypeAndUnit = "seconds and nanoseconds on vehicle shared time base; on the bench, disciplines the actuation ECU's per-node software clock to the CanTSyn Time Master on the simulation-time epoch (advancing at 1:1 with host wall-clock time)";
      attribute :>> timingQualityAndState = "holds actuation ECU local clock offset within 5 ms in magnitude of wall-clock time outside SC-EE-010, link loss, 300 ms delay or SC-EE-011 offset injection (REQ-EE-018)";
      attribute :>> transformationRule = "disciplines actuation ECU local node clock used for [-5 ms, +100 ms] command-age checks while leaving the > 200 ms absence timer on monotonic elapsed local time (REQ-EE-022)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "realize CanTSyn follower discipline in the software of the actuation ECU and verify REQ-EE-018 and REQ-EE-019; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedActuationFrameMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedActuationEnd
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU {
    item <'MAP-EE-TIMED-ACTUATION-FRAME'> eeTimedActuationFrameMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Driving-command CAN FD frame entering the actuation ECU from its zone
       * CAN FD bus or direct CAN FD link, with identical bytes on both routes.
       * Targets the element because command frames enter at two ports.
       */
      attribute :>> semanticSource = "EETimedCommandFrame typed at both command ports of the actuation ECU; its two signal values are DE4SDV_VSS_Extensions command signals; issueTime, sequenceCount and checkValue are protocol fields, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: command CAN FD frame layout read by actuation ECU, candidate";
      attribute :>> softwareContractMessage = "EETimedCommandFrame, one CAN FD frame per driving command, candidate";
      attribute :>> softwareContractField = "all five command parts and both VSS signal values, exact";
      attribute :>> dataTypeAndUnit = "eeTimedSteeringAngleSignal in degrees; eeTimedAccelerationSignal in m/s²; protocol detection parts unchanged from intake";
      attribute :>> timingQualityAndState = "checked upon arrival against actuation ECU local node clock across [-5 ms, +100 ms] of simulation time within 20 ms wall-clock carriage delay (REQ-EE-016, REQ-EE-019); > 200 ms monotonic absence triggers stop response (REQ-EE-022)";
      attribute :>> transformationRule = "checks the received CRC-32 check value over the other arriving parts, sequence count equal to reference count plus one, and issue time inside [-5 ms, +100 ms] of local node clock, computing no detection part anew (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "realize validity check and monotonic absence timer in the software of the actuation ECU and verify REQ-EE-016 to REQ-EE-022; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gap gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedAppliedCommandMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedActuationEnd
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedActuationECU.eeTimedAppliedCommandOut {
    item <'MAP-EE-TIMED-APPLIED-COMMAND'> eeTimedAppliedCommandMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Applied command leaving the actuation ECU for the subject vehicle
       * (REQ-EE-019, REQ-EE-021, REQ-EE-022). Carries the last valid command
       * or the latched 4 m/s² stop response.
       */
      attribute :>> semanticSource = "steering angle and acceleration given to the vehicle, typed by EETimedActuationOutput of phase 6; values match Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration from the last valid frame, or the stop response";
      attribute :>> softwareContractArtifact = "actuation ECU actuator output interfaces by role, set with the software of the actuation ECU; on the bench, the virtual vehicle of the software testbed stands in for them, candidate";
      attribute :>> softwareContractMessage = "EETimedActuationOutput, applied command or latched stop response, candidate";
      attribute :>> softwareContractField = "steeringAngle, acceleration, exact; actuator motion set-points come with software realization";
      attribute :>> dataTypeAndUnit = "steeringAngle in degrees, positive left; acceleration in m/s², negative decelerate";
      attribute :>> timingQualityAndState = "committed upon arrival check without queued delay within carriage delay (REQ-EE-019); stop response starts later than 200 ms and at most 300 ms of simulation time after last valid arrival or run start (REQ-EE-022)";
      attribute :>> transformationRule = "outputs last valid steeringAngle and acceleration; in stop response outputs 4 m/s² deceleration and last valid steeringAngle or 0° when none was applied";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "realize actuator output interfaces in the software of the actuation ECU and verify REQ-EE-019, REQ-EE-021 and REQ-EE-022; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gap gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedActuationIdentityFrameMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedActuationEnd
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU {
    item <'MAP-EE-TIMED-ACTUATION-IDENTITY'> eeTimedActuationIdentityFrameMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Startup identity CAN FD frame sent once by the actuation ECU before
       * the first driving command on its zone bus or direct link (REQ-EE-023).
       * Targets the element because startup identity leaves on two ports.
       */
      attribute :>> semanticSource = "startup identity report of the actuation ECU for REQ-EE-023 typed by EETimedNodeIdentityFrame: startup build and configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: startup identity CAN FD frame layout on zone bus and direct link, candidate";
      attribute :>> softwareContractMessage = "EETimedNodeIdentityFrame, one CAN FD frame at startup before the first command, candidate";
      attribute :>> softwareContractField = "node identifier, commit, source diff digest, configuration file SHA-256 digests and external runtime settings, candidate";
      attribute :>> dataTypeAndUnit = "fixed-width startup identity fields and hexadecimal SHA-256 digests, no vehicle signal unit";
      attribute :>> timingQualityAndState = "once per run at startup before the central computer takes the first driving command";
      attribute :>> transformationRule = "none: actuation ECU reports its local build, CanTSyn and software configuration identity unchanged";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "realize startup identity frame transmission in the software of the actuation ECU and verify REQ-EE-023; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedIdentityRecordMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedIdentityRecorder
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedCentralComputer.eeTimedNetworkSide {
    item <'MAP-EE-TIMED-IDENTITY-RECORD'> eeTimedIdentityRecordMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Timed network identity record written by the central computer network
       * side before taking the first driving command (REQ-EE-023). Targets the
       * element because the record file crosses no network port.
       */
      attribute :>> semanticSource = "timed network identity defined in phase 5: a run record of commit, diff, configuration file digests and verbatim runtime settings, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network identity record file written on the central computer as a System 1 self-report that System 2 only reads, candidate";
      attribute :>> softwareContractMessage = "one timed network identity record per run before taking the first driving command, candidate";
      attribute :>> softwareContractField = "active route, topology, commit, source diff, SHA-256 digests of all named configuration files including shaping and clock configs, and verbatim external runtime settings";
      attribute :>> dataTypeAndUnit = "strings and hexadecimal SHA-256 digests, no vehicle signal unit";
      attribute :>> timingQualityAndState = "once per run before the central computer network side takes the first driving command; enables judged build parity across paired SC-EE-008 and SC-EE-010 runs";
      attribute :>> transformationRule = "none: merges local and remote node identity values as read or hashed";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind configuration file paths in implementation and realize identity recording in the software of the central computer network side, then verify REQ-EE-023; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedRecorderBackboneIdentityMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedIdentityRecorder
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedCentralComputer.eeTimedNetworkSide.eeTimedBackboneIdentityIn {
    item <'MAP-EE-TIMED-RECORDER-BACKBONE-IDENTITY'> eeTimedRecorderBackboneIdentityMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Startup identity IEEE 1722 packets taken by the central computer
       * network side from the Ethernet backbone before the first driving
       * command (REQ-EE-023).
       */
      attribute :>> semanticSource = "startup identity packets entering the central computer network side from the Ethernet backbone typed by EETimedNodeIdentityPacket: startup metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: startup identity IEEE 1722 stream read by central identity recorder, candidate";
      attribute :>> softwareContractMessage = "EETimedNodeIdentityPacket carrying actuation zone controller, other zone controller and zone-route actuation ECU startup identity frames, candidate";
      attribute :>> softwareContractField = "eeTimedCarriedIdentityFrame, exact";
      attribute :>> dataTypeAndUnit = "startup identity frame bytes and hexadecimal SHA-256 digests, no vehicle signal unit";
      attribute :>> timingQualityAndState = "once per run at startup before the central computer network side takes the first driving command";
      attribute :>> transformationRule = "unpacks eeTimedCarriedIdentityFrame and merges each remote node identity into the run's timed network identity record unchanged";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "realize backbone startup identity collection in the software of the central computer network side and verify REQ-EE-023; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  allocation eeTimedRecorderDirectIdentityMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedIdentityRecorder
    to eeTimedVehicleNetworkPhysicalSystem.eeTimedCentralComputer.eeTimedNetworkSide.eeTimedDirectLinkIdentityIn {
    item <'MAP-EE-TIMED-RECORDER-DIRECT-IDENTITY'> eeTimedRecorderDirectIdentityMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Startup identity CAN FD frame taken by the central computer network
       * side from the direct link before the first driving command
       * (REQ-EE-023).
       */
      attribute :>> semanticSource = "startup identity frame entering the central computer network side from the direct CAN FD link typed by EETimedNodeIdentityFrame: startup metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: direct-link startup identity CAN FD frame layout read by central identity recorder, candidate";
      attribute :>> softwareContractMessage = "EETimedNodeIdentityFrame from the actuation ECU on the direct route at startup, candidate";
      attribute :>> softwareContractField = "node identifier, commit, source diff digest, configuration file SHA-256 digests and external runtime settings, candidate";
      attribute :>> dataTypeAndUnit = "fixed-width startup identity fields and hexadecimal SHA-256 digests, no vehicle signal unit";
      attribute :>> timingQualityAndState = "once per run at startup on the direct route before the central computer takes the first driving command";
      attribute :>> transformationRule = "merges the actuation ECU's reported node identity into the run's timed network identity record unchanged";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "realize direct-link startup identity collection in the software of the central computer network side and verify REQ-EE-023; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedNodeSoftwareOpen";
    }
  }

  /* ─── What phase 8 E/E decides on the framing records ─── */

  comment eeTimedPhase8ShapingMechanismChosen about gapEETimingShapingMechanismOpen
    /*
     * Chosen in System 1 (owner decision of 2026-12-05): IEEE 802.1Q
     * strict-priority queuing with VLAN PCP classes governs the Ethernet
     * backbone and Ethernet egress interfaces. High-priority classes carry
     * driving-command IEEE 1722 packets, IEEE 802.1AS clock-sync packets and
     * pre-run startup identity packets. Lower-priority best-effort classes
     * carry competing non-safety background Ethernet frames (REQ-EE-011,
     * REQ-EE-013, REQ-EE-015 to REQ-EE-017). IEEE 802.1Qbv time-aware gating
     * (ALT-EE-TIMING-QBV-001) remains a later hardware-TSN candidate. The host
     * readiness probe of 2026-12-05 shows software time-aware queuing stalls
     * under rate-limiting child queues on the target Linux testbed kernel.
     * Concrete PCP configuration files stay open by role
     * (gapEETimedConfigurationNamedByRole). Node software stays open for the
     * software realization (gapEETimedNodeSoftwareOpen).
     */

  comment eeTimedPhase8ClockSyncChosen about gapEETimingClockSyncModelOpen
    /*
     * Chosen in System 1 (owner decision of 2026-12-05): IEEE 802.1AS (gPTP)
     * and CAN FD CanTSyn synchronize all four compute nodes (REQ-EE-011,
     * REQ-EE-018). IEEE 802.1AS runs across the Ethernet backbone, and
     * AUTOSAR-style CanTSyn Sync and Follow-Up frames run on CAN FD. The
     * central computer network side acts as Ethernet Grandmaster and direct
     * CAN FD Time Master. Both zone controllers follow IEEE 802.1AS. The
     * actuation zone controller acts as zone CAN FD Time Master, and the
     * actuation ECU follows CanTSyn on the active route. System 1
     * synchronization roles stay distinct from System 2 software testbed
     * virtual-clock and offset-injection controls
     * (asmEETimingSoftwareTestbedBounds). Configuration files
     * (gapEETimedConfigurationNamedByRole) and node software
     * (gapEETimedNodeSoftwareOpen) stay open.
     */

  comment eeTimedPhase8TestbedQuestionsRefined about gapEETimingHostJitterAndPreemptRt, gapEETimingTestbedOrchestrationOpen
    /*
     * Refined, not closed: System 2 bench orchestration stays open until Phase
     * 10 bench selection. This E/E realization asks System 2 to stand in with
     * shared-capacity Ethernet strict-priority queuing matching IEEE 802.1Q
     * VLAN PCP classes. System 2 pairs that shaped run against an unshaped
     * FIFO baseline on the same host kernel
     * (asmEETimingControlledLoadComparison). It also asks System 2 to carry
     * real IEEE 802.1AS and CanTSyn messages over virtual links to discipline
     * per-node software clocks. System 2 injects +150 ms and -150 ms clock
     * offsets in SC-EE-011 and isolated single-link faults in SC-EE-012. It
     * captures kernel packet timestamps and host scheduling-noise telemetry.
     * The host readiness probe of 2026-12-05 tests kernel feasibility on the
     * non-PREEMPT_RT Linux testbed only. It establishes no Phase 10
     * verification verdict and no hardware timing claim.
     */

  comment eeTimedPhase8StartupIdentityScopeKept about eeTimingDiagnosticsOtaOutOfScope, eeTimingSensorFeedbackOutOfScope
    /*
     * Scope boundary kept: pre-run startup identity readback for REQ-EE-023
     * runs once per run across all three remote compute nodes. It completes
     * before the central computer takes the first driving command. It
     * introduces no runtime ECU diagnostics, no software update service and no
     * upstream vehicle sensor data on CAN. Those remain out of scope.
     */

  /* ─── Phase 8 E/E realization gaps ─── */

  item gapEETimedConfigurationNamedByRole : IncrementGap {
    doc /*
     * REQ-EE-023 hashes every file of the timed network configuration named in
     * Phase 8. This E/E realization names those configuration files by role
     * only. Those roles cover the four-node topology, link bindings, frame
     * layouts and IEEE 1722 streams. They include the IEEE 802.1Q VLAN PCP
     * strict-priority shaping configuration, the sole difference between
     * paired SC-EE-008 and SC-EE-010 runs. They also include the IEEE 802.1AS
     * and CanTSyn clock-synchronization configuration, zone-controller routing
     * entry, active-route setting and node software configurations. Concrete
     * repository paths come with Phase 10 implementation before REQ-EE-023
     * verification runs.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * Phase 10 binds all eleven source configuration paths and six ephemeral
     * runtime artifacts by SHA-256 in eeTimedBenchRuntimeTopology and records
     * pass for VC-EE-023 (EVID-EE-020 to EVID-EE-043). The record stays so
     * earlier references keep their subject.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }

  item gapEETimedNodeSoftwareOpen : IncrementGap {
    doc /*
     * This E/E realization places the five logical elements on four compute
     * nodes and wire frames on the links. It places no software. Node software
     * elements, execution runtime layers, local hardware abstraction boundaries
     * and SoftwareToNodeAssignment allocations stay open here. Upstream
     * Eclipse S-CORE contexts, competing-load contexts and actuator motion
     * set-points also belong to
     * DE4SDV_EENetworkTimingPhysicalSoftwareRealization.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * DE4SDV_EENetworkTimingPhysicalSoftwareRealization models all ten
     * software elements, five local HALs, twelve signal mappings and ten
     * SoftwareToNodeAssignment allocations. The record stays so earlier
     * references keep their subject.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }

  /* ─── Views framing all three Phase 1 Physical concerns ─── */

  view eeNetworkTimingPhysicalStructureView {
    viewpoint eeTimedPhysicalStructureViewpoint : PhysicalStructureDefinitionViewpoint {
      frame eeTimedTopologyStructureConcern;
    }
    expose eeTimedVehicleNetworkPhysicalSystem;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedEthernetBackbone;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneController;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneController;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneCANFDBus;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneCANFDBus;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedDirectCANFDLink;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuatedVehicle;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedNonActuationDestination;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    render asTreeDiagram;
  }

  view eeNetworkTimingPhysicalLogicalMappingView : MVD::MatrixView {
    viewpoint eeTimedPhysicalLogicalMappingViewpoint : PhysicalLogicalMappingViewpoint {
      frame eeClockSyncAllocationConcern;
    }
    view :>> rowView {
      expose EETimedVehicleNetworkLogicalSystem::eeTimedIdentityRecorder;
      expose EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer;
      expose EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier;
      expose EETimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier;
      expose EETimedVehicleNetworkLogicalSystem::eeTimedActuationEnd;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide;
      expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneController;
      expose eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneController;
      expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_EENetworkTimingPhysicalEERealization::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  view eeNetworkTimingTrafficShapingExchangeView {
    doc /*
     * Shows both driving-command routes, the isolated background path, clock
     * synchronization and startup identity readback across the timed zonal
     * network (eeTrafficShapingPathConcern). High-priority IEEE 802.1Q VLAN
     * PCP classes carry command packets, IEEE 802.1AS packets and startup
     * identity packets on the Ethernet backbone. Lower-priority classes carry
     * competing background Ethernet frames solely to the other zone controller
     * and non-actuation destination. Upstream Eclipse S-CORE and
     * competing-load software contexts enter at eeTimedNetworkSide in the
     * software realization. Every directed edge joins an out port to an in
     * port of one item. Only the other zone CAN FD bus attachment carries no
     * item.
     */
    viewpoint eeTimedTrafficShapingExchangeViewpoint : PhysicalInternalExchangeViewpoint {
      frame eeTrafficShapingPathConcern;
    }
    expose eeTimedVehicleNetworkPhysicalSystem;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedBackbonePacketOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedBackboneBackgroundOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedBackboneClockSyncOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedDirectLinkFrameOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedDirectLinkClockSyncOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedBackboneIdentityIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedDirectLinkIdentityIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide::eeTimedDrivingCommandIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide::eeTimedCompetingBoundaryIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide::eeTimedBackbonePacketOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide::eeTimedBackboneBackgroundOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide::eeTimedBackboneClockSyncOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide::eeTimedDirectLinkFrameOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide::eeTimedDirectLinkClockSyncOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide::eeTimedBackboneIdentityIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer::eeTimedNetworkSide::eeTimedDirectLinkIdentityIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedEthernetBackbone;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedEthernetBackbone::eeTimedPacketIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedEthernetBackbone::eeTimedPacketOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedEthernetBackbone::eeTimedBackgroundIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedEthernetBackbone::eeTimedBackgroundOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedEthernetBackbone::eeTimedClockSyncIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedEthernetBackbone::eeTimedActuationZoneClockSyncOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedEthernetBackbone::eeTimedOtherZoneClockSyncOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedEthernetBackbone::eeTimedActuationZoneIdentityIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedEthernetBackbone::eeTimedOtherZoneIdentityIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedEthernetBackbone::eeTimedIdentityPacketOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneController;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneController::eeTimedPacketIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneController::eeTimedClockSyncIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneController::eeTimedFrameOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneController::eeTimedCanClockSyncOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneController::eeTimedZoneBusIdentityIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneController::eeTimedBackboneIdentityOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneController;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneController::eeTimedBackgroundIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneController::eeTimedClockSyncIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneController::eeTimedBackgroundOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneController::eeTimedBackboneIdentityOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneController::eeTimedZoneBusAttachment;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneCANFDBus;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneCANFDBus::eeTimedFrameIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneCANFDBus::eeTimedFrameOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneCANFDBus::eeTimedClockSyncIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneCANFDBus::eeTimedClockSyncOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneCANFDBus::eeTimedIdentityFrameIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneCANFDBus::eeTimedIdentityFrameOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneCANFDBus;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneCANFDBus::eeTimedZoneControllerAttachment;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedDirectCANFDLink;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedDirectCANFDLink::eeTimedFrameIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedDirectCANFDLink::eeTimedFrameOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedDirectCANFDLink::eeTimedClockSyncIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedDirectCANFDLink::eeTimedClockSyncOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedDirectCANFDLink::eeTimedIdentityFrameIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedDirectCANFDLink::eeTimedIdentityFrameOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU::eeTimedZoneBusFrameIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU::eeTimedDirectLinkFrameIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU::eeTimedZoneBusClockSyncIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU::eeTimedDirectLinkClockSyncIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU::eeTimedAppliedCommandOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU::eeTimedZoneBusIdentityOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU::eeTimedDirectLinkIdentityOut;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuatedVehicle;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedActuatedVehicle::eeTimedAppliedCommandIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedNonActuationDestination;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedNonActuationDestination::eeTimedBackgroundIn;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedBackbonePacketFromCentralComputer;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedBackbonePacketToActuationZone;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedZoneBusFrameFromZoneController;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedZoneBusFrameToActuationECU;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedDirectLinkFrameFromCentralComputer;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedDirectLinkFrameToActuationECU;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedBackboneBackgroundFromCentralComputer;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedBackboneBackgroundToOtherZone;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedBackgroundToNonActuationDestination;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedBackboneClockSyncFromCentralComputer;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedBackboneClockSyncToActuationZone;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedBackboneClockSyncToOtherZone;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedZoneBusClockSyncFromZoneController;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedZoneBusClockSyncToActuationECU;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedDirectLinkClockSyncFromCentralComputer;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedDirectLinkClockSyncToActuationECU;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedZoneBusIdentityFromActuationECU;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedZoneBusIdentityToZoneController;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedBackboneIdentityFromActuationZone;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedBackboneIdentityFromOtherZone;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedBackboneIdentityToCentralComputer;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedDirectLinkIdentityFromActuationECU;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedDirectLinkIdentityToCentralComputer;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedAppliedCommandToVehicle;
    expose eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneBusOnZoneController;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::InterfaceUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    render asInterconnectionDiagram;
  }
}
