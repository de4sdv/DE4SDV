/*
 * Living 150% E/E vehicle-network physical E/E realization (SAF Physical
 * Domain, ADR 0030): four compute nodes, four physical links, IEEE 802.1Q
 * strict-priority shaping, and IEEE 802.1AS plus CanTSyn clock synchronization.
 *
 * Refactor-equivalence provenance (ADR 0029): consolidated by inspection from
 * INC-EE-001 (BL-EE-001-P11, commit 95d63671) and INC-EE-002 (BL-EE-002-P11,
 * commit eb23f669) anchored at tag baseline/pre-mbple-consolidation-2026-12
 * (commit 1ff71fdc) and configuration-management/baselines/bl-ee-001-p11.md
 * and bl-ee-002-p11.md. Retained verdicts stay bound to their executed
 * pre-refactor commits; no fresh runtime execution is claimed here.
 */

package DE4SDV_VehicleNetworkPhysicalEERealization {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_MethodProcess::SystemToSoftwareSignalMappingCandidate;
  private import DE4SDV_MethodProcess::LogicalToSoftwareSignalMappingRecord;
  private import DE4SDV_MethodProcess::SignalMappingDisposition;
  private import DE4SDV_TraceVocabulary::PhysicalEERealization;
  private import DE4SDV_ExecutionEnvironments::ComputeNode;
  private import DE4SDV_DriverAssistancePhysicalSoftwareRealization::DrivingCommandEventPayload;
  private import DE4SDV_VehicleNetworkSystem::VehicleNetworkSystem;
  private import DE4SDV_VehicleNetworkSystem::eeTopologyStructureConcern;
  private import DE4SDV_VehicleNetworkSystem::eeClockSyncAllocationConcern;
  private import DE4SDV_VehicleNetworkSystem::eeTrafficShapingPathConcern;
  private import DE4SDV_VehicleNetworkOperationalContext::CompetingBackgroundTraffic;
  private import DE4SDV_VehicleNetworkFunctionalArchitecture::EEDrivingCommandInput;
  private import DE4SDV_VehicleNetworkFunctionalArchitecture::EEActuationOutput;
  private import DE4SDV_VehicleNetworkFunctionalArchitecture::EEElementIdentityReport;
  private import DE4SDV_VehicleNetworkLogicalArchitecture::VehicleNetworkLogicalSystem;
  private import DE4SDV_VehicleNetworkNeedsRequirements::reqTopologyExtendsZonalRoutes;
  private import DE4SDV_VehicleNetworkNeedsRequirements::reqIsolateActiveRouteAndBackgroundPath;
  private import DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_Acceleration;
  private import DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_SteeringAngle;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* ─── The wire items on the links ─── */

  item def EECommandFrame :> EEDrivingCommandInput {
    doc /*
     * Driving command on CAN FD links: one CAN FD frame per command, reusing
     * the INC-EE-001 layout (asmEECommandFromDrivingBaseline). The central
     * computer network side builds this frame unchanged from the five parts it
     * takes. The actuation ECU receives the exact bytes on both routes
     * (REQ-EE-014, REQ-EE-020). Beside the inherited steering angle and
     * acceleration, two attributes carry DE4SDV_VSS_Extensions command
     * signals. eeSteeringAngleSignal holds steeringAngle in degrees,
     * positive to the left. eeAccelerationSignal holds acceleration in
     * m/s², negative to decelerate. The issue time, sequence count and CRC-32
     * check value are protocol fields, no vehicle signal. The timed network
     * frame-layout configuration role fixes its CAN FD identifier and byte
     * layout.
     */
    attribute eeSteeringAngleSignal : Vehicle_ADAS_Driving_Command_SteeringAngle;
    attribute eeAccelerationSignal : Vehicle_ADAS_Driving_Command_Acceleration;
  }

  item def EECommandPacket {
    doc /*
     * IEEE 1722 ACF_CAN Ethernet packet carrying one EECommandFrame over
     * the Ethernet backbone from the central computer network side to the
     * actuation zone controller. Tagged in the high-priority IEEE 802.1Q VLAN
     * PCP class so strict-priority queuing protects command carriage under
     * competing load (REQ-EE-016, REQ-EE-017). Nothing in the packet changes
     * any part of the carried frame (REQ-EE-020). Frame-layout and shaping
     * configuration roles fix its stream, address and PCP value. A
     * vehicle-network packet, no vehicle signal (MAP-EE-ZONE-ROUTE-PACKET).
     */
    item eeCarriedFrame : EECommandFrame;
  }

  item def EEBackgroundEthernetFrame :> CompetingBackgroundTraffic {
    doc /*
     * Competing non-safety background Ethernet frame carrying bulk-burst or
     * steady flows across the background path (REQ-EE-013, REQ-EE-015). Tagged
     * in the lower-priority IEEE 802.1Q VLAN PCP best-effort class on the
     * Ethernet backbone. Travels solely from the central computer network side
     * through the Ethernet backbone and the other zone controller to the
     * non-actuation destination. Carries no driving command and no vehicle
     * signal. Shaping and traffic-class configuration roles fix its PCP value
     * and destination address.
     */
  }

  item def EEEthernetClockSyncPacket {
    doc /*
     * IEEE 802.1AS (gPTP) Sync or Follow-Up Ethernet packet on the Ethernet
     * backbone. It carries the central computer network node's synchronized
     * time base to both zone controllers (REQ-EE-011, REQ-EE-018). Tagged in
     * the high-priority IEEE 802.1Q VLAN PCP class so competing background
     * bursts do not starve Ethernet clock synchronization. Protocol
     * time-synchronization packet, no vehicle signal. Clock-synchronization
     * configuration roles fix its sync interval and domain parameters.
     */
  }

  item def EECanClockSyncFrame {
    doc /*
     * AUTOSAR-style CAN FD time-synchronization (CanTSyn Sync or Follow-Up)
     * frame carrying the synchronized time base to the actuation ECU
     * (REQ-EE-011, REQ-EE-018). On the zone-controller route, the actuation
     * zone controller sends it over its zone CAN FD bus. On the direct route,
     * the central computer network side sends it over the direct CAN FD link.
     * Protocol time-synchronization frame, no vehicle signal.
     * Clock-synchronization configuration roles fix its CAN FD identifier and
     * sync interval.
     */
  }

  item def EENodeIdentityFrame :> EEElementIdentityReport {
    doc /*
     * Startup identity CAN FD frame sent once by a remote compute node before
     * the central computer network side takes the first driving command
     * (REQ-EE-023). Carries that node's build commit, source diff digest,
     * configuration file SHA-256 digests and external runtime settings
     * verbatim. Frame-layout configuration roles fix its identifier and
     * layout. Startup configuration metadata, no vehicle signal, no upstream
     * vehicle sensor data and no runtime diagnostics or OTA update path.
     */
  }

  item def EENodeIdentityPacket {
    doc /*
     * IEEE 1722 Ethernet packet holding one EENodeIdentityFrame sent over
     * the Ethernet backbone to the central computer network side before a
     * run's first driving command (REQ-EE-023). Tagged in the high-priority
     * IEEE 802.1Q VLAN PCP class. Carries startup identity from the actuation
     * zone controller, the other zone controller, and on the zone route the
     * actuation ECU. Startup configuration metadata, no vehicle signal
     * (MAP-EE-ACTUATION-ZONE-IDENTITY, MAP-EE-OTHER-ZONE-IDENTITY).
     */
    item eeCarriedIdentityFrame : EENodeIdentityFrame;
  }

  /* ─── The ports: one item each, plus one item-less bus attachment ─── */

  port def EEBoundaryCommandIn {
    doc /*
     * Command boundary interface of the timed vehicle network (REQ-EE-012).
     * Receives each driving command as the driver-assistance increment's
     * mw::com event gives it to the central computer network side.
     */
    in item eeDrivingCommand : DrivingCommandEventPayload;
  }

  port def EEBoundaryCompetingTrafficIn {
    doc /*
     * Competing-load boundary interface on the central computer network side
     * (REQ-EE-013, REQ-EE-015). Receives bulk-burst and steady non-safety
     * background Ethernet frames from external vehicle-domain applications.
     */
    in item eeCompetingTraffic : EEBackgroundEthernetFrame;
  }

  port def EECommandPacketOut {
    doc /*
     * High-priority driving-command IEEE 1722 packet leaving the central
     * computer onto the Ethernet backbone, or leaving the backbone toward the
     * actuation zone controller.
     */
    out item eeCommandPacket : EECommandPacket;
  }

  port def EECommandPacketIn {
    doc /*
     * High-priority driving-command IEEE 1722 packet entering the Ethernet
     * backbone or the actuation zone controller.
     */
    in item eeCommandPacket : EECommandPacket;
  }

  port def EECommandFrameOut {
    doc /*
     * Driving-command CAN FD frame leaving an element onto a CAN FD link, or
     * leaving that link toward the actuation ECU.
     */
    out item eeCommandFrame : EECommandFrame;
  }

  port def EECommandFrameIn {
    doc /*
     * Driving-command CAN FD frame entering the actuation-zone CAN FD bus, the
     * direct CAN FD link or the actuation ECU.
     */
    in item eeCommandFrame : EECommandFrame;
  }

  port def EEBackgroundFrameOut {
    doc /*
     * Lower-priority competing background Ethernet frame leaving the central
     * computer onto the backbone. It also covers frames leaving the backbone
     * or the other zone controller.
     */
    out item eeBackgroundFrame : EEBackgroundEthernetFrame;
  }

  port def EEBackgroundFrameIn {
    doc /*
     * Lower-priority competing background Ethernet frame entering the Ethernet
     * backbone, the other zone controller or the non-actuation destination.
     */
    in item eeBackgroundFrame : EEBackgroundEthernetFrame;
  }

  port def EEEthernetClockSyncOut {
    doc /*
     * High-priority IEEE 802.1AS Ethernet clock-synchronization packet leaving
     * the central computer Grandmaster onto the Ethernet backbone, or leaving
     * the backbone toward a zone controller.
     */
    out item eeEthernetClockSync : EEEthernetClockSyncPacket;
  }

  port def EEEthernetClockSyncIn {
    doc /*
     * High-priority IEEE 802.1AS Ethernet clock-synchronization packet
     * entering the Ethernet backbone or a zone controller.
     */
    in item eeEthernetClockSync : EEEthernetClockSyncPacket;
  }

  port def EECanClockSyncOut {
    doc /*
     * CanTSyn CAN FD clock-synchronization frame leaving a CAN Time Master
     * onto a CAN FD link, or leaving that link toward the actuation ECU.
     */
    out item eeCanClockSync : EECanClockSyncFrame;
  }

  port def EECanClockSyncIn {
    doc /*
     * CanTSyn CAN FD clock-synchronization frame entering the actuation-zone
     * CAN FD bus, the direct CAN FD link or the actuation ECU.
     */
    in item eeCanClockSync : EECanClockSyncFrame;
  }

  port def EENodeIdentityPacketOut {
    doc /*
     * Startup identity IEEE 1722 packet leaving either zone controller onto
     * the backbone. It also covers that packet leaving the backbone toward
     * the central computer (REQ-EE-023).
     */
    out item eeNodeIdentityPacket : EENodeIdentityPacket;
  }

  port def EENodeIdentityPacketIn {
    doc /*
     * Startup identity IEEE 1722 packet entering the Ethernet backbone or the
     * central computer network side before the first driving command
     * (REQ-EE-023).
     */
    in item eeNodeIdentityPacket : EENodeIdentityPacket;
  }

  port def EENodeIdentityFrameOut {
    doc /*
     * Startup identity CAN FD frame leaving the actuation ECU onto a CAN FD
     * link. It also covers that frame leaving a CAN FD link (REQ-EE-023).
     */
    out item eeNodeIdentityFrame : EENodeIdentityFrame;
  }

  port def EENodeIdentityFrameIn {
    doc /*
     * Startup identity CAN FD frame entering a CAN FD link, the actuation zone
     * controller or the central computer network side (REQ-EE-023).
     */
    in item eeNodeIdentityFrame : EENodeIdentityFrame;
  }

  port def EEAppliedCommandOut {
    doc /*
     * Applied steering angle and acceleration, or stop response, leaving the
     * actuation ECU for the subject vehicle.
     */
    out item eeAppliedCommand : EEActuationOutput;
  }

  port def EEAppliedCommandIn {
    doc /*
     * Applied steering angle and acceleration, or stop response, entering the
     * subject vehicle's steering, drive and brakes.
     */
    in item eeAppliedCommand : EEActuationOutput;
  }

  port def EENetworkAttachment {
    doc /*
     * Physical attachment between the other zone controller and its zone CAN
     * FD bus. Carries no driving command, no competing background traffic, no
     * clock synchronization and no startup identity item (REQ-EE-013).
     */
  }

  /* ─── The four active compute-node elements carrying the logical roles ─── */

  part def EECentralComputerNetworkSide {
    doc /*
     * Carries identityRecorder, commandCarrier,
     * backgroundCarrier and clockSynchronizer on the central
     * computer. Takes each driving command at eeDrivingCommandIn solely
     * from the Eclipse S-CORE path as a DrivingCommandEventPayload
     * (REQ-EE-012). Builds one EECommandFrame unchanged without computing
     * any detection part anew (REQ-EE-020). Applies IEEE 802.1Q
     * strict-priority egress VLAN PCP tagging on its Ethernet backbone port.
     * High priority covers EECommandPacket and
     * EEEthernetClockSyncPacket. Lower priority covers
     * EEBackgroundEthernetFrame taken at eeCompetingBoundaryIn
     * (REQ-EE-011, REQ-EE-013, REQ-EE-015 to REQ-EE-017). On the direct route,
     * sends EECommandFrame onto the direct CAN FD link. Acts as
     * IEEE 802.1AS Ethernet Grandmaster and direct CAN FD CanTSyn Time Master,
     * anchoring the timed vehicle network clock (REQ-EE-018). Before taking a
     * run's first driving command, collects startup identity reports from all
     * three remote compute nodes (REQ-EE-023). It writes the timed network
     * identity as a System 1 self-report that System 2 only reads. Its node
     * software sits in DE4SDV_VehicleNetworkPhysicalSoftwareRealization. On
     * the bench, a node of the software testbed stands in for it.
     */
    port eeDrivingCommandIn : EEBoundaryCommandIn;
    port eeCompetingBoundaryIn : EEBoundaryCompetingTrafficIn;
    port eeBackbonePacketOut : EECommandPacketOut;
    port eeBackboneBackgroundOut : EEBackgroundFrameOut;
    port eeBackboneClockSyncOut : EEEthernetClockSyncOut;
    port eeDirectLinkFrameOut : EECommandFrameOut;
    port eeDirectLinkClockSyncOut : EECanClockSyncOut;
    port eeBackboneIdentityIn : EENodeIdentityPacketIn;
    port eeDirectLinkIdentityIn : EENodeIdentityFrameIn;
  }

  part def EEActuationZoneController :> ComputeNode {
    doc /*
     * Carries commandCarrier and clockSynchronizer on the
     * actuation-zone gateway between the Ethernet backbone and its zone CAN FD
     * bus (REQ-EE-011). Takes each high-priority EECommandPacket from the
     * backbone, unpacks the carried EECommandFrame onto its zone CAN FD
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
     * operating system and no qualification. Its node software sits in
     * DE4SDV_VehicleNetworkPhysicalSoftwareRealization. On the bench, a node
     * of the software testbed stands in for it.
     */
    port eePacketIn : EECommandPacketIn;
    port eeClockSyncIn : EEEthernetClockSyncIn;
    port eeFrameOut : EECommandFrameOut;
    port eeCanClockSyncOut : EECanClockSyncOut;
    port eeZoneBusIdentityIn : EENodeIdentityFrameIn;
    port eeBackboneIdentityOut : EENodeIdentityPacketOut;
  }

  part def EEOtherZoneController :> ComputeNode {
    doc /*
     * Carries backgroundCarrier and clockSynchronizer on the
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
     * system and no qualification. Its node software sits in
     * DE4SDV_VehicleNetworkPhysicalSoftwareRealization. On the bench, a node
     * of the software testbed stands in for it.
     */
    port eeBackgroundIn : EEBackgroundFrameIn;
    port eeClockSyncIn : EEEthernetClockSyncIn;
    port eeBackgroundOut : EEBackgroundFrameOut;
    port eeBackboneIdentityOut : EENodeIdentityPacketOut;
    port eeZoneBusAttachment : EENetworkAttachment;
  }

  part def EEActuationECU :> ComputeNode {
    doc /*
     * Carries actuationEnd and clockSynchronizer at the end of
     * both driving-command routes (REQ-EE-011). Takes each EECommandFrame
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
     * Its node software and actuator set-point conversion sit in
     * DE4SDV_VehicleNetworkPhysicalSoftwareRealization. On the bench, a node
     * of the software testbed stands in for it.
     */
    port eeZoneBusFrameIn : EECommandFrameIn;
    port eeDirectLinkFrameIn : EECommandFrameIn;
    port eeZoneBusClockSyncIn : EECanClockSyncIn;
    port eeDirectLinkClockSyncIn : EECanClockSyncIn;
    port eeAppliedCommandOut : EEAppliedCommandOut;
    port eeZoneBusIdentityOut : EENodeIdentityFrameOut;
    port eeDirectLinkIdentityOut : EENodeIdentityFrameOut;
  }

  /* ─── The central computer hosting the network side ─── */

  part def EECentralComputer :> ComputeNode {
    doc /*
     * Central computer of the timed zonal vehicle network, declared once in
     * this E/E realization for INC-EE-002. Its typing as a vehicle compute
     * node of the execution environments claims no board, no operating system
     * and no qualification. No platform layer is claimed either. Only its
     * network side belongs inside the timed vehicle network boundary. Three
     * external central-computer parts stay outside this boundary: the command
     * source, Eclipse S-CORE path and background-traffic applications. Those
     * external software contexts enter in the software realization. All seven
     * network-facing ports bind directly to eeNetworkSide. Its node software
     * and runtime layers sit in
     * DE4SDV_VehicleNetworkPhysicalSoftwareRealization. On the bench, a host
     * of the software testbed stands in for it.
     */
    port eeBackbonePacketOut : EECommandPacketOut;
    port eeBackboneBackgroundOut : EEBackgroundFrameOut;
    port eeBackboneClockSyncOut : EEEthernetClockSyncOut;
    port eeDirectLinkFrameOut : EECommandFrameOut;
    port eeDirectLinkClockSyncOut : EECanClockSyncOut;
    port eeBackboneIdentityIn : EENodeIdentityPacketIn;
    port eeDirectLinkIdentityIn : EENodeIdentityFrameIn;
    part eeNetworkSide : EECentralComputerNetworkSide;
    bind eeBackbonePacketOut = eeNetworkSide.eeBackbonePacketOut;
    bind eeBackboneBackgroundOut = eeNetworkSide.eeBackboneBackgroundOut;
    bind eeBackboneClockSyncOut = eeNetworkSide.eeBackboneClockSyncOut;
    bind eeDirectLinkFrameOut = eeNetworkSide.eeDirectLinkFrameOut;
    bind eeDirectLinkClockSyncOut = eeNetworkSide.eeDirectLinkClockSyncOut;
    bind eeBackboneIdentityIn = eeNetworkSide.eeBackboneIdentityIn;
    bind eeDirectLinkIdentityIn = eeNetworkSide.eeDirectLinkIdentityIn;
  }

  /* ─── The four links: they carry frames, shape egress and compute nothing ─── */

  part def EEEthernetBackbone {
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
    port eePacketIn : EECommandPacketIn;
    port eePacketOut : EECommandPacketOut;
    port eeBackgroundIn : EEBackgroundFrameIn;
    port eeBackgroundOut : EEBackgroundFrameOut;
    port eeClockSyncIn : EEEthernetClockSyncIn;
    port eeActuationZoneClockSyncOut : EEEthernetClockSyncOut;
    port eeOtherZoneClockSyncOut : EEEthernetClockSyncOut;
    port eeActuationZoneIdentityIn : EENodeIdentityPacketIn;
    port eeOtherZoneIdentityIn : EENodeIdentityPacketIn;
    port eeIdentityPacketOut : EENodeIdentityPacketOut;
  }

  part def EEActuationZoneCANFDBus {
    doc /*
     * CAN FD bus of the actuation zone on the zone-controller route
     * (REQ-EE-011). Carries each EECommandFrame and each
     * EECanClockSyncFrame from the actuation zone controller to the
     * actuation ECU unchanged (REQ-EE-014, REQ-EE-018, REQ-EE-020). Before the
     * first driving command, carries the actuation ECU's startup identity
     * frame back to the actuation zone controller (REQ-EE-023). Carries zero
     * competing background traffic (REQ-EE-013). It computes nothing and
     * receives no logical allocation; signal mappings name it. On the bench, a
     * virtual CAN FD bus of the software testbed stands in for it.
     */
    port eeFrameIn : EECommandFrameIn;
    port eeFrameOut : EECommandFrameOut;
    port eeClockSyncIn : EECanClockSyncIn;
    port eeClockSyncOut : EECanClockSyncOut;
    port eeIdentityFrameIn : EENodeIdentityFrameIn;
    port eeIdentityFrameOut : EENodeIdentityFrameOut;
  }

  part def EEOtherZoneCANFDBus {
    doc /*
     * CAN FD bus of the non-actuation zone in the four-node zonal topology
     * (REQ-EE-011). Neither driving-command route nor competing background
     * Ethernet traffic crosses it (REQ-EE-013). Carries no vehicle-network
     * item, computes nothing and receives no logical allocation. On the bench,
     * a virtual CAN FD bus of the software testbed stands in for it.
     */
    port eeZoneControllerAttachment : EENetworkAttachment;
  }

  part def EEDirectCANFDLink {
    doc /*
     * Direct CAN FD link joining the central computer to the actuation ECU
     * while bypassing the Ethernet backbone and both zone controllers
     * (REQ-EE-011). Carries each EECommandFrame and direct
     * EECanClockSyncFrame unchanged under concurrent backbone load
     * (REQ-EE-014, REQ-EE-018, REQ-EE-020). Before the first driving command
     * on the direct route, carries the actuation ECU's startup identity frame
     * back to the central computer network side (REQ-EE-023). Carries zero
     * competing background traffic (REQ-EE-013). It computes nothing and
     * receives no logical allocation; signal mappings name it. On the bench, a
     * virtual CAN FD link of the software testbed stands in for it.
     */
    port eeFrameIn : EECommandFrameIn;
    port eeFrameOut : EECommandFrameOut;
    port eeClockSyncIn : EECanClockSyncIn;
    port eeClockSyncOut : EECanClockSyncOut;
    port eeIdentityFrameIn : EENodeIdentityFrameIn;
    port eeIdentityFrameOut : EENodeIdentityFrameOut;
  }

  /* ─── External System 1 context sinks ─── */

  part def EEActuatedVehicle {
    doc /*
     * Subject vehicle driven by the actuation ECU, modeled as System 1
     * context. Its steering, drive and brakes take only the applied command or
     * stop response and send zero upstream sensor feedback back. Carries no
     * logical element of the timed vehicle network. On the bench, the virtual
     * vehicle of the software testbed stands in for it.
     */
    port eeAppliedCommandIn : EEAppliedCommandIn;
  }

  part def EENonActuationDestinationContext {
    doc /*
     * External non-actuation destination outside the timed vehicle network,
     * modeled as System 1 context. Takes only carried competing non-safety
     * background Ethernet frames from the other zone controller across the
     * non-actuation boundary interface and sends nothing back (REQ-EE-013,
     * REQ-EE-015). Carries no logical element of the timed vehicle network. On
     * the bench, a background sink of the software testbed stands in for it.
     */
    port eeBackgroundIn : EEBackgroundFrameIn;
  }

  /* ─── The timed vehicle network physical E/E system ─── */

  #PhysicalEERealization part def VehicleNetworkEERealization :> VehicleNetworkSystem {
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
    part eeCentralComputer : EECentralComputer;
    part eeEthernetBackbone : EEEthernetBackbone;
    part eeActuationZoneController : EEActuationZoneController;
    part eeOtherZoneController : EEOtherZoneController;
    part eeActuationZoneCANFDBus : EEActuationZoneCANFDBus;
    part eeOtherZoneCANFDBus : EEOtherZoneCANFDBus;
    part eeDirectCANFDLink : EEDirectCANFDLink;
    part eeActuationECU : EEActuationECU;
    ref part eeActuatedVehicle : EEActuatedVehicle;
    ref part eeNonActuationDestination : EENonActuationDestinationContext;

    // Zone-controller driving-command route.
    connection eeBackbonePacketFromCentralComputer
      connect eeCentralComputer.eeBackbonePacketOut to eeEthernetBackbone.eePacketIn;
    connection eeBackbonePacketToActuationZone
      connect eeEthernetBackbone.eePacketOut to eeActuationZoneController.eePacketIn;
    connection eeZoneBusFrameFromZoneController
      connect eeActuationZoneController.eeFrameOut to eeActuationZoneCANFDBus.eeFrameIn;
    connection eeZoneBusFrameToActuationECU
      connect eeActuationZoneCANFDBus.eeFrameOut to eeActuationECU.eeZoneBusFrameIn;

    // Direct driving-command route bypassing backbone and zone controllers.
    connection eeDirectLinkFrameFromCentralComputer
      connect eeCentralComputer.eeDirectLinkFrameOut to eeDirectCANFDLink.eeFrameIn;
    connection eeDirectLinkFrameToActuationECU
      connect eeDirectCANFDLink.eeFrameOut to eeActuationECU.eeDirectLinkFrameIn;

    // Competing background traffic path confined away from actuation elements.
    connection eeBackboneBackgroundFromCentralComputer
      connect eeCentralComputer.eeBackboneBackgroundOut to eeEthernetBackbone.eeBackgroundIn;
    connection eeBackboneBackgroundToOtherZone
      connect eeEthernetBackbone.eeBackgroundOut to eeOtherZoneController.eeBackgroundIn;
    connection eeBackgroundToNonActuationDestination
      connect eeOtherZoneController.eeBackgroundOut to eeNonActuationDestination.eeBackgroundIn;

    // Node clock synchronization across all four compute nodes (IEEE 802.1AS and CanTSyn).
    connection eeBackboneClockSyncFromCentralComputer
      connect eeCentralComputer.eeBackboneClockSyncOut to eeEthernetBackbone.eeClockSyncIn;
    connection eeBackboneClockSyncToActuationZone
      connect eeEthernetBackbone.eeActuationZoneClockSyncOut to eeActuationZoneController.eeClockSyncIn;
    connection eeBackboneClockSyncToOtherZone
      connect eeEthernetBackbone.eeOtherZoneClockSyncOut to eeOtherZoneController.eeClockSyncIn;
    connection eeZoneBusClockSyncFromZoneController
      connect eeActuationZoneController.eeCanClockSyncOut to eeActuationZoneCANFDBus.eeClockSyncIn;
    connection eeZoneBusClockSyncToActuationECU
      connect eeActuationZoneCANFDBus.eeClockSyncOut to eeActuationECU.eeZoneBusClockSyncIn;
    connection eeDirectLinkClockSyncFromCentralComputer
      connect eeCentralComputer.eeDirectLinkClockSyncOut to eeDirectCANFDLink.eeClockSyncIn;
    connection eeDirectLinkClockSyncToActuationECU
      connect eeDirectCANFDLink.eeClockSyncOut to eeActuationECU.eeDirectLinkClockSyncIn;

    // Startup identity readback across all three remote compute nodes before the first command (REQ-EE-023).
    connection eeZoneBusIdentityFromActuationECU
      connect eeActuationECU.eeZoneBusIdentityOut to eeActuationZoneCANFDBus.eeIdentityFrameIn;
    connection eeZoneBusIdentityToZoneController
      connect eeActuationZoneCANFDBus.eeIdentityFrameOut to eeActuationZoneController.eeZoneBusIdentityIn;
    connection eeBackboneIdentityFromActuationZone
      connect eeActuationZoneController.eeBackboneIdentityOut to eeEthernetBackbone.eeActuationZoneIdentityIn;
    connection eeBackboneIdentityFromOtherZone
      connect eeOtherZoneController.eeBackboneIdentityOut to eeEthernetBackbone.eeOtherZoneIdentityIn;
    connection eeBackboneIdentityToCentralComputer
      connect eeEthernetBackbone.eeIdentityPacketOut to eeCentralComputer.eeBackboneIdentityIn;
    connection eeDirectLinkIdentityFromActuationECU
      connect eeActuationECU.eeDirectLinkIdentityOut to eeDirectCANFDLink.eeIdentityFrameIn;
    connection eeDirectLinkIdentityToCentralComputer
      connect eeDirectCANFDLink.eeIdentityFrameOut to eeCentralComputer.eeDirectLinkIdentityIn;

    // Applied actuation command to the subject vehicle.
    connection eeAppliedCommandToVehicle
      connect eeActuationECU.eeAppliedCommandOut to eeActuatedVehicle.eeAppliedCommandIn;

    // Other zone CAN FD bus attachment carrying no item.
    connection eeOtherZoneBusOnZoneController
      connect eeOtherZoneController.eeZoneBusAttachment to eeOtherZoneCANFDBus.eeZoneControllerAttachment;
  }

  part vehicleNetworkEERealization : VehicleNetworkEERealization {
    doc /*
     * Timed vehicle network as the Phase 8 views draw it: the single usage of
     * VehicleNetworkEERealization. Depicts the physical realization of
     * the operational context's vehicleNetwork and binds to nothing.
     */
  }

  /* ─── Logical-to-physical allocations (allocatedTo) ─── */

  allocation eeRecorderToNetworkSide
    allocate VehicleNetworkLogicalSystem::identityRecorder
    to vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide;
  allocation eeCommandCarrierToNetworkSide
    allocate VehicleNetworkLogicalSystem::commandCarrier
    to vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide;
  allocation eeCommandCarrierToActuationZone
    allocate VehicleNetworkLogicalSystem::commandCarrier
    to vehicleNetworkEERealization::eeActuationZoneController;
  allocation eeBackgroundCarrierToNetworkSide
    allocate VehicleNetworkLogicalSystem::backgroundCarrier
    to vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide;
  allocation eeBackgroundCarrierToOtherZone
    allocate VehicleNetworkLogicalSystem::backgroundCarrier
    to vehicleNetworkEERealization::eeOtherZoneController;
  allocation eeClockSyncToNetworkSide
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide;
  allocation eeClockSyncToActuationZone
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkEERealization::eeActuationZoneController;
  allocation eeClockSyncToOtherZone
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkEERealization::eeOtherZoneController;
  allocation eeClockSyncToActuationECU
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkEERealization::eeActuationECU;
  allocation eeActuationEndToActuationECU
    allocate VehicleNetworkLogicalSystem::actuationEnd
    to vehicleNetworkEERealization::eeActuationECU;

  /* ─── Structural requirements and baseline lineage carried by dependency ─── */

  dependency eePhysicalSystemCarriesTopologyAndTimingElements
    from VehicleNetworkEERealization to reqTopologyExtendsZonalRoutes;
  dependency eePhysicalSystemCarriesPathIsolation
    from VehicleNetworkEERealization to reqIsolateActiveRouteAndBackgroundPath;

  /* ─── Signal mappings: complete coverage of all ten logical-to-physical pairs ─── */

  allocation eeScoreCommandMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::commandCarrier
    to vehicleNetworkEERealization.eeCentralComputer.eeNetworkSide.eeDrivingCommandIn {
    item <'MAP-EE-SCORE-COMMAND'> eeScoreCommandMappingRecord : LogicalToSoftwareSignalMappingRecord {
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
      attribute :>> transformationRule = "none: network side packs all five parts unchanged into EECommandFrame without recomputing any detection part (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target OS/hardware Eclipse S-CORE mw::com intake once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-012 and REQ-EE-016 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); framing assumption asmEECommandFromDrivingBaseline; System 1 target OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeZoneRoutePacketMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::commandCarrier
    to vehicleNetworkEERealization.eeCentralComputer.eeNetworkSide.eeBackbonePacketOut {
    item <'MAP-EE-ZONE-ROUTE-PACKET'> eeZoneRoutePacketMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * High-priority IEEE 1722 command packet leaving the central computer
       * network side onto the Ethernet backbone toward the actuation zone
       * controller (REQ-EE-013, REQ-EE-014, REQ-EE-016, REQ-EE-017).
       */
      attribute :>> semanticSource = "EECommandFrame held unchanged inside EECommandPacket in the high-priority IEEE 802.1Q VLAN PCP class: a vehicle-network packet, no vehicle signal; carried steeringAngle and acceleration keep their DE4SDV_VSS_Extensions typing";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: command frame layout, IEEE 1722 stream and IEEE 802.1Q high-priority VLAN PCP class on Ethernet backbone, candidate";
      attribute :>> softwareContractMessage = "EECommandPacket holding one EECommandFrame per driving command on the zone-controller route, candidate";
      attribute :>> softwareContractField = "eeCarriedFrame with all five command parts and two VSS signal values, exact; outer IEEE 1722 and VLAN PCP headers set by configuration";
      attribute :>> dataTypeAndUnit = "frame bytes unchanged from network-side build; VLAN PCP integer priority class";
      attribute :>> timingQualityAndState = "one packet per driving command at 100 ms cadence in strict-priority high queue; contributes to 20 ms ceiling (REQ-EE-016) and 5 ms spread (REQ-EE-017)";
      attribute :>> transformationRule = "encapsulates EECommandFrame into IEEE 1722 with high-priority VLAN PCP tag; backbone computes nothing and alters no detection part (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target frame-layout and IEEE 802.1Q VLAN PCP hardware configuration once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-013, REQ-EE-014, REQ-EE-016 and REQ-EE-017 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeDirectLinkFrameMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::commandCarrier
    to vehicleNetworkEERealization.eeCentralComputer.eeNetworkSide.eeDirectLinkFrameOut {
    item <'MAP-EE-DIRECT-LINK-FRAME'> eeDirectLinkFrameMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Driving-command CAN FD frame leaving the central computer network side
       * over the direct CAN FD link to the actuation ECU (REQ-EE-013,
       * REQ-EE-014, REQ-EE-016, REQ-EE-017).
       */
      attribute :>> semanticSource = "EECommandFrame typed at port; eeSteeringAngleSignal and eeAccelerationSignal are DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; issueTime, sequenceCount and checkValue are protocol fields, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: command CAN FD frame layout on the direct CAN FD link, candidate";
      attribute :>> softwareContractMessage = "EECommandFrame, one CAN FD frame per driving command on the direct route, candidate";
      attribute :>> softwareContractField = "steeringAngle, acceleration, issueTime, sequenceCount, checkValue, eeSteeringAngleSignal, eeAccelerationSignal, exact";
      attribute :>> dataTypeAndUnit = "eeSteeringAngleSignal in degrees; eeAccelerationSignal in m/s²; protocol detection parts unchanged from command intake";
      attribute :>> timingQualityAndState = "one CAN FD frame per driving command at 100 ms cadence bypassing backbone and zone controllers; within 20 ms ceiling and 5 ms spread";
      attribute :>> transformationRule = "maps steeringAngle and acceleration directly to VSS attributes and sends all five parts unchanged; direct link computes nothing (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target direct-link CAN FD hardware configuration once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-013, REQ-EE-014, REQ-EE-016 and REQ-EE-017 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeZoneBusFrameMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::commandCarrier
    to vehicleNetworkEERealization.eeActuationZoneController.eeFrameOut {
    item <'MAP-EE-ZONE-BUS-FRAME'> eeZoneBusFrameMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Driving-command CAN FD frame unpacked verbatim from IEEE 1722 onto the
       * actuation-zone CAN FD bus by the actuation zone controller (REQ-EE-014,
       * REQ-EE-020).
       */
      attribute :>> semanticSource = "EECommandFrame typed at port; eeSteeringAngleSignal and eeAccelerationSignal are DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; issueTime, sequenceCount and checkValue are protocol fields, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: actuation-zone CAN FD frame layout and zone-controller routing entry, candidate";
      attribute :>> softwareContractMessage = "EECommandFrame, one CAN FD frame per received EECommandPacket, candidate";
      attribute :>> softwareContractField = "all five command parts and both VSS signal values unchanged from packet payload, exact";
      attribute :>> dataTypeAndUnit = "eeSteeringAngleSignal in degrees; eeAccelerationSignal in m/s²; protocol detection parts unchanged";
      attribute :>> timingQualityAndState = "one CAN FD frame per packet reaching the actuation zone controller; zone bus computes nothing";
      attribute :>> transformationRule = "zone controller unpacks eeCarriedFrame onto actuation-zone CAN FD bus without repacking or recomputing any detection part (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target zone-controller CAN FD routing and unpack firmware once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-014 and REQ-EE-020 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeActuationZoneIdentityPacketMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::commandCarrier
    to vehicleNetworkEERealization.eeActuationZoneController.eeBackboneIdentityOut {
    item <'MAP-EE-ACTUATION-ZONE-IDENTITY'> eeActuationZoneIdentityPacketMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Startup identity IEEE 1722 packet sent by the actuation zone controller
       * onto the Ethernet backbone before the first driving command
       * (REQ-EE-023).
       */
      attribute :>> semanticSource = "startup identity frame of the actuation zone controller and, on the zone route, that of the actuation ECU held in EENodeIdentityPacket for REQ-EE-023: startup metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: startup identity IEEE 1722 stream on Ethernet backbone, candidate";
      attribute :>> softwareContractMessage = "EENodeIdentityPacket carrying one EENodeIdentityFrame at startup before the first command, candidate";
      attribute :>> softwareContractField = "eeCarriedIdentityFrame unchanged, exact";
      attribute :>> dataTypeAndUnit = "startup identity fields and hexadecimal SHA-256 digests, no vehicle signal unit";
      attribute :>> timingQualityAndState = "once per run at startup in high-priority VLAN PCP class before the first driving command";
      attribute :>> transformationRule = "encapsulates own and zone-route actuation ECU startup identity frames into IEEE 1722 packets unchanged";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target startup identity reporting on the actuation zone controller once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-023 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeCompetingTrafficBoundaryMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::backgroundCarrier
    to vehicleNetworkEERealization.eeCentralComputer.eeNetworkSide.eeCompetingBoundaryIn {
    item <'MAP-EE-COMPETING-BOUNDARY'> eeCompetingTrafficBoundaryMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Competing non-safety background Ethernet frames entering the central
       * computer network side at the competing-load boundary interface
       * (REQ-EE-013, REQ-EE-015).
       */
      attribute :>> semanticSource = "competing non-safety bulk-burst and steady Ethernet frames typed by EEBackgroundEthernetFrame: non-actuation background payload, no vehicle signal";
      attribute :>> softwareContractArtifact = "competing-load boundary Ethernet interface on central computer network side and background traffic-class configuration, candidate";
      attribute :>> softwareContractMessage = "EEBackgroundEthernetFrame, bulk-burst and steady non-safety flows, candidate";
      attribute :>> softwareContractField = "Ethernet payload bytes and lower-priority class marker, candidate";
      attribute :>> dataTypeAndUnit = "octet stream and byte counts for the 80% carriage criterion (REQ-EE-015), no vehicle signal unit";
      attribute :>> timingQualityAndState = "continuous steady and periodic bulk-burst load offered across the run alongside the 10 Hz driving-command stream";
      attribute :>> transformationRule = "tags offered background frames in lower-priority IEEE 802.1Q VLAN PCP class and directs them solely onto the background path (REQ-EE-013)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target competing-load ingress configuration once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-013 and REQ-EE-015 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeBackboneBackgroundMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::backgroundCarrier
    to vehicleNetworkEERealization.eeCentralComputer.eeNetworkSide.eeBackboneBackgroundOut {
    item <'MAP-EE-BACKBONE-BACKGROUND'> eeBackboneBackgroundMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Lower-priority competing background Ethernet frames leaving the central
       * computer network side onto the Ethernet backbone solely toward the
       * other zone controller (REQ-EE-013, REQ-EE-015).
       */
      attribute :>> semanticSource = "EEBackgroundEthernetFrame tagged in lower-priority IEEE 802.1Q VLAN PCP class on Ethernet backbone: non-actuation background traffic, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: IEEE 802.1Q lower-priority VLAN PCP class and background destination address on Ethernet backbone, candidate";
      attribute :>> softwareContractMessage = "EEBackgroundEthernetFrame, bulk-burst and steady flows on the background path, candidate";
      attribute :>> softwareContractField = "VLAN PCP tag, non-actuation destination address and background payload bytes, candidate";
      attribute :>> dataTypeAndUnit = "octet stream, byte counts and integer VLAN PCP value, no vehicle signal unit";
      attribute :>> timingQualityAndState = "scheduled in strict-priority lower queue behind command and clock-sync traffic while carrying at least 80% of offered bytes without backbone link loss (REQ-EE-015)";
      attribute :>> transformationRule = "backbone sends lower-priority frames strictly to the other zone controller with zero path to actuation elements (REQ-EE-013)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target IEEE 802.1Q lower-priority traffic-class hardware configuration once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-013 and REQ-EE-015 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeOtherZoneBackgroundOutMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::backgroundCarrier
    to vehicleNetworkEERealization.eeOtherZoneController.eeBackgroundOut {
    item <'MAP-EE-NON-ACTUATION-OUT'> eeOtherZoneBackgroundOutMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Carried competing background Ethernet frames leaving the other zone
       * controller across the non-actuation boundary interface to the
       * non-actuation destination (REQ-EE-013, REQ-EE-015).
       */
      attribute :>> semanticSource = "carried EEBackgroundEthernetFrame leaving across the non-actuation boundary interface: non-actuation background traffic, no vehicle signal";
      attribute :>> softwareContractArtifact = "non-actuation boundary Ethernet interface on the other zone controller, candidate";
      attribute :>> softwareContractMessage = "EEBackgroundEthernetFrame received from backbone and given to non-actuation destination, candidate";
      attribute :>> softwareContractField = "carried background payload bytes, candidate";
      attribute :>> dataTypeAndUnit = "octet stream and carried byte count for the 80% criterion (REQ-EE-015), no vehicle signal unit";
      attribute :>> timingQualityAndState = "at least 80% of offered background bytes carried in every run without Ethernet backbone link loss (REQ-EE-015); zero flow returns";
      attribute :>> transformationRule = "hands received background Ethernet frames straight to non-actuation destination without entering the other zone CAN FD bus or actuation path (REQ-EE-013)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target other-zone background sink egress once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-013 and REQ-EE-015 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeOtherZoneIdentityPacketMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::backgroundCarrier
    to vehicleNetworkEERealization.eeOtherZoneController.eeBackboneIdentityOut {
    item <'MAP-EE-OTHER-ZONE-IDENTITY'> eeOtherZoneIdentityPacketMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Startup identity IEEE 1722 packet sent by the other zone controller
       * onto the Ethernet backbone before the first driving command
       * (REQ-EE-023).
       */
      attribute :>> semanticSource = "startup identity frame of the other zone controller held in EENodeIdentityPacket for REQ-EE-023: startup build, background-path and clock-sync metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: startup identity IEEE 1722 stream from the other zone controller, candidate";
      attribute :>> softwareContractMessage = "EENodeIdentityPacket carrying one EENodeIdentityFrame at startup before the first command, candidate";
      attribute :>> softwareContractField = "eeCarriedIdentityFrame unchanged, exact";
      attribute :>> dataTypeAndUnit = "startup identity fields and hexadecimal SHA-256 digests, no vehicle signal unit";
      attribute :>> timingQualityAndState = "once per run at startup in high-priority VLAN PCP class before the first driving command";
      attribute :>> transformationRule = "encapsulates the other zone controller's local build and configuration identity unchanged";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target startup identity reporting on the other zone controller once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-023 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeBackboneClockSyncMasterMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkEERealization.eeCentralComputer.eeNetworkSide.eeBackboneClockSyncOut {
    item <'MAP-EE-GPTP-MASTER'> eeBackboneClockSyncMasterMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * IEEE 802.1AS (gPTP) Sync and Follow-Up packets sent from the central
       * computer Grandmaster over the Ethernet backbone to both zone
       * controllers (REQ-EE-011, REQ-EE-018).
       */
      attribute :>> semanticSource = "IEEE 802.1AS gPTP Sync and Follow-Up time-synchronization packet typed by EEEthernetClockSyncPacket: protocol clock metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network clock-synchronization configuration by role: IEEE 802.1AS Grandmaster profile and high-priority VLAN PCP class on Ethernet backbone, candidate";
      attribute :>> softwareContractMessage = "EEEthernetClockSyncPacket, periodic Sync and Follow-Up messages, candidate";
      attribute :>> softwareContractField = "domain number, sequence identifier, precise origin timestamp and correction field, candidate";
      attribute :>> dataTypeAndUnit = "seconds and nanoseconds on vehicle shared time base; on the bench, anchored to simulation time advancing at 1:1 with host wall-clock time";
      attribute :>> timingQualityAndState = "periodic sync cadence in high-priority VLAN PCP class supporting the 5 ms wall-clock offset bound (REQ-EE-018)";
      attribute :>> transformationRule = "central computer Grandmaster emits local node clock origin timestamps unchanged; backbone sends copies to both zone controllers";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target IEEE 802.1AS Grandmaster hardware configuration once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-018 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeDirectCanClockSyncMasterMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkEERealization.eeCentralComputer.eeNetworkSide.eeDirectLinkClockSyncOut {
    item <'MAP-EE-DIRECT-CANTSYN'> eeDirectCanClockSyncMasterMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * CanTSyn Sync and Follow-Up CAN FD frames sent from the central
       * computer Time Master over the direct CAN FD link (REQ-EE-011,
       * REQ-EE-018).
       */
      attribute :>> semanticSource = "AUTOSAR-style CanTSyn Sync and Follow-Up CAN FD frame typed by EECanClockSyncFrame: protocol clock metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network clock-synchronization configuration by role: CanTSyn Time Master frame layout on the direct CAN FD link, candidate";
      attribute :>> softwareContractMessage = "EECanClockSyncFrame, periodic Sync and Follow-Up CAN FD frames on the direct route, candidate";
      attribute :>> softwareContractField = "time domain, sequence counter, seconds part and nanoseconds part, candidate";
      attribute :>> dataTypeAndUnit = "seconds and nanoseconds on vehicle shared time base; on the bench, anchored to simulation time at 1:1 with wall-clock time";
      attribute :>> timingQualityAndState = "periodic sync cadence over the direct CAN FD link holding actuation ECU clock offset within 5 ms in magnitude of wall-clock time (REQ-EE-018)";
      attribute :>> transformationRule = "central computer emits local node clock Sync and Follow-Up frames unchanged; direct link computes nothing";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target direct-link CanTSyn Time Master hardware configuration once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-018 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeActuationZoneClockSyncFollowerMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkEERealization.eeActuationZoneController.eeClockSyncIn {
    item <'MAP-EE-ACTUATION-ZONE-GPTP'> eeActuationZoneClockSyncFollowerMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * IEEE 802.1AS (gPTP) Sync and Follow-Up packets received by the
       * actuation zone controller from the Ethernet backbone (REQ-EE-011,
       * REQ-EE-018).
       */
      attribute :>> semanticSource = "IEEE 802.1AS gPTP packet entering the actuation zone controller typed by EEEthernetClockSyncPacket: protocol clock metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network clock-synchronization configuration by role: IEEE 802.1AS follower profile on actuation zone controller, candidate";
      attribute :>> softwareContractMessage = "EEEthernetClockSyncPacket received from Ethernet backbone, candidate";
      attribute :>> softwareContractField = "domain number, sequence identifier, precise origin timestamp and correction field, candidate";
      attribute :>> dataTypeAndUnit = "seconds and nanoseconds on vehicle shared time base";
      attribute :>> timingQualityAndState = "holds actuation zone controller local clock offset within 5 ms in magnitude of wall-clock time outside SC-EE-010, link loss, 300 ms delay or SC-EE-011 offset injection (REQ-EE-018)";
      attribute :>> transformationRule = "actuation zone controller updates its local clock discipline from received gPTP timestamps and never alters driving-command issueTime (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target IEEE 802.1AS follower hardware configuration on the actuation zone controller once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-018 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeZoneBusCanClockSyncMasterMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkEERealization.eeActuationZoneController.eeCanClockSyncOut {
    item <'MAP-EE-ZONE-CANTSYN'> eeZoneBusCanClockSyncMasterMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * CanTSyn Sync and Follow-Up CAN FD frames sent from the actuation zone
       * controller over its zone CAN FD bus (REQ-EE-011, REQ-EE-018).
       */
      attribute :>> semanticSource = "AUTOSAR-style CanTSyn Sync and Follow-Up CAN FD frame typed by EECanClockSyncFrame: protocol clock metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network clock-synchronization configuration by role: CanTSyn Time Master frame layout on actuation-zone CAN FD bus, candidate";
      attribute :>> softwareContractMessage = "EECanClockSyncFrame, periodic Sync and Follow-Up CAN FD frames on zone-controller route, candidate";
      attribute :>> softwareContractField = "time domain, sequence counter, seconds part and nanoseconds part, candidate";
      attribute :>> dataTypeAndUnit = "seconds and nanoseconds derived from the actuation zone controller's gPTP-disciplined local clock";
      attribute :>> timingQualityAndState = "periodic sync cadence over zone CAN FD bus supporting the 5 ms wall-clock offset bound at the actuation ECU (REQ-EE-018)";
      attribute :>> transformationRule = "zone controller translates its gPTP-disciplined local time into CanTSyn Sync and Follow-Up frames independently of driving commands";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target zone-bus CanTSyn Time Master hardware configuration once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-018 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeOtherZoneClockSyncFollowerMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkEERealization.eeOtherZoneController.eeClockSyncIn {
    item <'MAP-EE-OTHER-ZONE-GPTP'> eeOtherZoneClockSyncFollowerMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * IEEE 802.1AS (gPTP) Sync and Follow-Up packets received by the other
       * zone controller from the Ethernet backbone (REQ-EE-011, REQ-EE-018).
       */
      attribute :>> semanticSource = "IEEE 802.1AS gPTP packet entering the other zone controller typed by EEEthernetClockSyncPacket: protocol clock metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network clock-synchronization configuration by role: IEEE 802.1AS follower profile on other zone controller, candidate";
      attribute :>> softwareContractMessage = "EEEthernetClockSyncPacket received from Ethernet backbone, candidate";
      attribute :>> softwareContractField = "domain number, sequence identifier, precise origin timestamp and correction field, candidate";
      attribute :>> dataTypeAndUnit = "seconds and nanoseconds on vehicle shared time base";
      attribute :>> timingQualityAndState = "holds other zone controller local clock offset within 5 ms in magnitude of wall-clock time outside SC-EE-010, link loss, 300 ms delay or SC-EE-011 offset injection (REQ-EE-018)";
      attribute :>> transformationRule = "other zone controller updates its local clock discipline from received gPTP timestamps; touches zero driving commands (REQ-EE-013)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target IEEE 802.1AS follower hardware configuration on the other zone controller once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-018 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeActuationECUClockSyncFollowerMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkEERealization::eeActuationECU {
    item <'MAP-EE-ACTUATION-CANTSYN'> eeActuationECUClockSyncFollowerMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * CanTSyn Sync and Follow-Up frames received by the actuation ECU on its
       * zone bus or direct link. Targets the element because two ports receive
       * sync frames.
       */
      attribute :>> semanticSource = "AUTOSAR-style CanTSyn Sync and Follow-Up CAN FD frame entering the actuation ECU at eeZoneBusClockSyncIn or eeDirectLinkClockSyncIn: protocol clock metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network clock-synchronization configuration by role: CanTSyn follower profile on actuation ECU, candidate";
      attribute :>> softwareContractMessage = "EECanClockSyncFrame received on the active CAN FD link, candidate";
      attribute :>> softwareContractField = "time domain, sequence counter, seconds part and nanoseconds part, candidate";
      attribute :>> dataTypeAndUnit = "seconds and nanoseconds on vehicle shared time base; on the bench, disciplines the actuation ECU's per-node software clock to the CanTSyn Time Master on the simulation-time epoch (advancing at 1:1 with host wall-clock time)";
      attribute :>> timingQualityAndState = "holds actuation ECU local clock offset within 5 ms in magnitude of wall-clock time outside SC-EE-010, link loss, 300 ms delay or SC-EE-011 offset injection (REQ-EE-018)";
      attribute :>> transformationRule = "disciplines actuation ECU local node clock used for [-5 ms, +100 ms] command-age checks while leaving the > 200 ms absence timer on monotonic elapsed local time (REQ-EE-022)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target CanTSyn follower hardware configuration on the actuation ECU once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-018 and REQ-EE-019 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeActuationFrameMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::actuationEnd
    to vehicleNetworkEERealization::eeActuationECU {
    item <'MAP-EE-ACTUATION-FRAME'> eeActuationFrameMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Driving-command CAN FD frame entering the actuation ECU from its zone
       * CAN FD bus or direct CAN FD link, with identical bytes on both routes.
       * Targets the element because command frames enter at two ports.
       */
      attribute :>> semanticSource = "EECommandFrame typed at both command ports of the actuation ECU; its two signal values are DE4SDV_VSS_Extensions command signals; issueTime, sequenceCount and checkValue are protocol fields, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: command CAN FD frame layout read by actuation ECU, candidate";
      attribute :>> softwareContractMessage = "EECommandFrame, one CAN FD frame per driving command, candidate";
      attribute :>> softwareContractField = "all five command parts and both VSS signal values, exact";
      attribute :>> dataTypeAndUnit = "eeSteeringAngleSignal in degrees; eeAccelerationSignal in m/s²; protocol detection parts unchanged from intake";
      attribute :>> timingQualityAndState = "checked upon arrival against actuation ECU local node clock across [-5 ms, +100 ms] of simulation time within 20 ms wall-clock carriage delay (REQ-EE-016, REQ-EE-019); > 200 ms monotonic absence triggers stop response (REQ-EE-022)";
      attribute :>> transformationRule = "checks the received CRC-32 check value over the other arriving parts, sequence count equal to reference count plus one, and issue time inside [-5 ms, +100 ms] of local node clock, computing no detection part anew (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target actuation-ECU validity check and monotonic absence timer drivers once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-016 to REQ-EE-022 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeAppliedCommandMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::actuationEnd
    to vehicleNetworkEERealization.eeActuationECU.eeAppliedCommandOut {
    item <'MAP-EE-APPLIED-COMMAND'> eeAppliedCommandMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Applied command leaving the actuation ECU for the subject vehicle
       * (REQ-EE-019, REQ-EE-021, REQ-EE-022). Carries the last valid command
       * or the latched 4 m/s² stop response.
       */
      attribute :>> semanticSource = "steering angle and acceleration given to the vehicle, typed by EEActuationOutput of phase 6; values match Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration from the last valid frame, or the stop response";
      attribute :>> softwareContractArtifact = "actuation ECU actuator output interfaces by role, set with the software of the actuation ECU; on the bench, the virtual vehicle of the software testbed stands in for them, candidate";
      attribute :>> softwareContractMessage = "EEActuationOutput, applied command or latched stop response, candidate";
      attribute :>> softwareContractField = "steeringAngle, acceleration, exact; actuator motion set-points come with software realization";
      attribute :>> dataTypeAndUnit = "steeringAngle in degrees, positive left; acceleration in m/s², negative decelerate";
      attribute :>> timingQualityAndState = "committed upon arrival check without queued delay within carriage delay (REQ-EE-019); stop response starts later than 200 ms and at most 300 ms of simulation time after last valid arrival or run start (REQ-EE-022)";
      attribute :>> transformationRule = "outputs last valid steeringAngle and acceleration; in stop response outputs 4 m/s² deceleration and last valid steeringAngle or 0° when none was applied";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target actuator output hardware interfaces on the actuation ECU once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-019, REQ-EE-021 and REQ-EE-022 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeActuationIdentityFrameMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::actuationEnd
    to vehicleNetworkEERealization::eeActuationECU {
    item <'MAP-EE-ACTUATION-IDENTITY'> eeActuationIdentityFrameMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Startup identity CAN FD frame sent once by the actuation ECU before
       * the first driving command on its zone bus or direct link (REQ-EE-023).
       * Targets the element because startup identity leaves on two ports.
       */
      attribute :>> semanticSource = "startup identity report of the actuation ECU for REQ-EE-023 typed by EENodeIdentityFrame: startup build and configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: startup identity CAN FD frame layout on zone bus and direct link, candidate";
      attribute :>> softwareContractMessage = "EENodeIdentityFrame, one CAN FD frame at startup before the first command, candidate";
      attribute :>> softwareContractField = "node identifier, commit, source diff digest, configuration file SHA-256 digests and external runtime settings, candidate";
      attribute :>> dataTypeAndUnit = "fixed-width startup identity fields and hexadecimal SHA-256 digests, no vehicle signal unit";
      attribute :>> timingQualityAndState = "once per run at startup before the central computer takes the first driving command";
      attribute :>> transformationRule = "none: actuation ECU reports its local build, CanTSyn and software configuration identity unchanged";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target startup identity frame transmission on the actuation ECU once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-023 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeIdentityRecordMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::identityRecorder
    to vehicleNetworkEERealization.eeCentralComputer.eeNetworkSide {
    item <'MAP-EE-IDENTITY-RECORD'> eeIdentityRecordMappingRecord : LogicalToSoftwareSignalMappingRecord {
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
      attribute :>> nextAction = "bind System 1 target configuration file paths and identity recording on the central computer once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-023 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeRecorderBackboneIdentityMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::identityRecorder
    to vehicleNetworkEERealization.eeCentralComputer.eeNetworkSide.eeBackboneIdentityIn {
    item <'MAP-EE-RECORDER-BACKBONE-IDENTITY'> eeRecorderBackboneIdentityMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Startup identity IEEE 1722 packets taken by the central computer
       * network side from the Ethernet backbone before the first driving
       * command (REQ-EE-023).
       */
      attribute :>> semanticSource = "startup identity packets entering the central computer network side from the Ethernet backbone typed by EENodeIdentityPacket: startup metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: startup identity IEEE 1722 stream read by central identity recorder, candidate";
      attribute :>> softwareContractMessage = "EENodeIdentityPacket carrying actuation zone controller, other zone controller and zone-route actuation ECU startup identity frames, candidate";
      attribute :>> softwareContractField = "eeCarriedIdentityFrame, exact";
      attribute :>> dataTypeAndUnit = "startup identity frame bytes and hexadecimal SHA-256 digests, no vehicle signal unit";
      attribute :>> timingQualityAndState = "once per run at startup before the central computer network side takes the first driving command";
      attribute :>> transformationRule = "unpacks eeCarriedIdentityFrame and merges each remote node identity into the run's timed network identity record unchanged";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target backbone startup identity collection on the central computer once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-023 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeRecorderDirectIdentityMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::identityRecorder
    to vehicleNetworkEERealization.eeCentralComputer.eeNetworkSide.eeDirectLinkIdentityIn {
    item <'MAP-EE-RECORDER-DIRECT-IDENTITY'> eeRecorderDirectIdentityMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Startup identity CAN FD frame taken by the central computer network
       * side from the direct link before the first driving command
       * (REQ-EE-023).
       */
      attribute :>> semanticSource = "startup identity frame entering the central computer network side from the direct CAN FD link typed by EENodeIdentityFrame: startup metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "timed network communication matrix by role: direct-link startup identity CAN FD frame layout read by central identity recorder, candidate";
      attribute :>> softwareContractMessage = "EENodeIdentityFrame from the actuation ECU on the direct route at startup, candidate";
      attribute :>> softwareContractField = "node identifier, commit, source diff digest, configuration file SHA-256 digests and external runtime settings, candidate";
      attribute :>> dataTypeAndUnit = "fixed-width startup identity fields and hexadecimal SHA-256 digests, no vehicle signal unit";
      attribute :>> timingQualityAndState = "once per run at startup on the direct route before the central computer takes the first driving command";
      attribute :>> transformationRule = "merges the actuation ECU's reported node identity into the run's timed network identity record unchanged";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target direct-link startup identity collection on the central computer once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-023 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 target OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  /* ─── What phase 8 E/E decides on the framing records ─── */

  comment eePhase8ShapingMechanismChosen
    /*
     * Chosen in System 1: IEEE 802.1Q strict-priority queuing with VLAN PCP
     * classes governs the Ethernet backbone and Ethernet egress interfaces.
     * High-priority classes carry driving-command IEEE 1722 packets, IEEE
     * 802.1AS clock-sync packets, and startup identity packets. Lower-priority
     * classes carry competing background Ethernet frames (REQ-EE-011,
     * REQ-EE-013, REQ-EE-015 to REQ-EE-017). IEEE 802.1Qbv time-aware gating
     * stays a later hardware-TSN candidate.
     */

  comment eePhase8ClockSyncChosen
    /*
     * Chosen in System 1: IEEE 802.1AS (gPTP) and CAN FD CanTSyn synchronize
     * all four compute nodes (REQ-EE-011, REQ-EE-018). The central computer
     * network side acts as Ethernet Grandmaster and direct CAN FD Time Master.
     * Both zone controllers follow IEEE 802.1AS, the actuation zone controller
     * acts as zone CAN FD Time Master, and the actuation ECU follows CanTSyn.
     * System 1 synchronization roles stay distinct from System 2 controls.
     */

  comment eePhase8StartupIdentityScopeKept
    /*
     * Pre-run startup identity readback for REQ-EE-023 runs once per run across
     * all three remote compute nodes before taking the first driving command.
     * It introduces no runtime ECU diagnostics, software update service, or
     * upstream vehicle sensor data on CAN.
     */

  /* ─── Phase 8 E/E realization gaps ─── */

  item gapEECentralComputerHandover : IncrementGap {
    doc /*
     * DE4SDV_HmiDisplayPhysicalSoftwareRealization currently declares its own
     * HmiDisplayCentralComputer node, and this package still declares
     * EECentralComputer and the other shared compute nodes locally during
     * transition. Platform-software consolidation lifts the shared compute
     * nodes once into Level 1 VehicleEERealization. HMI consolidation then
     * assigns HMI software onto that central computer via package-level
     * SoftwareToNodeAssignment (ADR 0030).
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  /* ─── Views framing all three Phase 1 Physical concerns ─── */

  view eeVehicleNetworkPhysicalStructureView {
    viewpoint eePhysicalStructureViewpoint : PhysicalStructureDefinitionViewpoint {
      frame eeTopologyStructureConcern;
    }
    expose vehicleNetworkEERealization;
    expose vehicleNetworkEERealization::eeCentralComputer;
    expose vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide;
    expose vehicleNetworkEERealization::eeEthernetBackbone;
    expose vehicleNetworkEERealization::eeActuationZoneController;
    expose vehicleNetworkEERealization::eeOtherZoneController;
    expose vehicleNetworkEERealization::eeActuationZoneCANFDBus;
    expose vehicleNetworkEERealization::eeOtherZoneCANFDBus;
    expose vehicleNetworkEERealization::eeDirectCANFDLink;
    expose vehicleNetworkEERealization::eeActuationECU;
    expose vehicleNetworkEERealization::eeActuatedVehicle;
    expose vehicleNetworkEERealization::eeNonActuationDestination;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    render asTreeDiagram;
  }

  view eeVehicleNetworkPhysicalLogicalMappingView : MVD::MatrixView {
    viewpoint eePhysicalLogicalMappingViewpoint : PhysicalLogicalMappingViewpoint {
      frame eeClockSyncAllocationConcern;
    }
    view :>> rowView {
      expose VehicleNetworkLogicalSystem::identityRecorder;
      expose VehicleNetworkLogicalSystem::clockSynchronizer;
      expose VehicleNetworkLogicalSystem::commandCarrier;
      expose VehicleNetworkLogicalSystem::backgroundCarrier;
      expose VehicleNetworkLogicalSystem::actuationEnd;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide;
      expose vehicleNetworkEERealization::eeActuationZoneController;
      expose vehicleNetworkEERealization::eeOtherZoneController;
      expose vehicleNetworkEERealization::eeActuationECU;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_VehicleNetworkPhysicalEERealization::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  view eeVehicleNetworkTrafficShapingExchangeView {
    doc /*
     * Shows both driving-command routes, the isolated background path, clock
     * synchronization and startup identity readback across the timed zonal
     * network (eeTrafficShapingPathConcern). High-priority IEEE 802.1Q VLAN
     * PCP classes carry command packets, IEEE 802.1AS packets and startup
     * identity packets on the Ethernet backbone. Lower-priority classes carry
     * competing background Ethernet frames solely to the other zone controller
     * and non-actuation destination. Upstream Eclipse S-CORE and
     * competing-load software contexts enter at eeNetworkSide in the
     * software realization. Every directed edge joins an out port to an in
     * port of one item. Only the other zone CAN FD bus attachment carries no
     * item.
     */
    viewpoint eeTrafficShapingExchangeViewpoint : PhysicalInternalExchangeViewpoint {
      frame eeTrafficShapingPathConcern;
    }
    expose vehicleNetworkEERealization;
    expose vehicleNetworkEERealization::eeCentralComputer;
    expose vehicleNetworkEERealization::eeCentralComputer::eeBackbonePacketOut;
    expose vehicleNetworkEERealization::eeCentralComputer::eeBackboneBackgroundOut;
    expose vehicleNetworkEERealization::eeCentralComputer::eeBackboneClockSyncOut;
    expose vehicleNetworkEERealization::eeCentralComputer::eeDirectLinkFrameOut;
    expose vehicleNetworkEERealization::eeCentralComputer::eeDirectLinkClockSyncOut;
    expose vehicleNetworkEERealization::eeCentralComputer::eeBackboneIdentityIn;
    expose vehicleNetworkEERealization::eeCentralComputer::eeDirectLinkIdentityIn;
    expose vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide;
    expose vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide::eeDrivingCommandIn;
    expose vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide::eeCompetingBoundaryIn;
    expose vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide::eeBackbonePacketOut;
    expose vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide::eeBackboneBackgroundOut;
    expose vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide::eeBackboneClockSyncOut;
    expose vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide::eeDirectLinkFrameOut;
    expose vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide::eeDirectLinkClockSyncOut;
    expose vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide::eeBackboneIdentityIn;
    expose vehicleNetworkEERealization::eeCentralComputer::eeNetworkSide::eeDirectLinkIdentityIn;
    expose vehicleNetworkEERealization::eeEthernetBackbone;
    expose vehicleNetworkEERealization::eeEthernetBackbone::eePacketIn;
    expose vehicleNetworkEERealization::eeEthernetBackbone::eePacketOut;
    expose vehicleNetworkEERealization::eeEthernetBackbone::eeBackgroundIn;
    expose vehicleNetworkEERealization::eeEthernetBackbone::eeBackgroundOut;
    expose vehicleNetworkEERealization::eeEthernetBackbone::eeClockSyncIn;
    expose vehicleNetworkEERealization::eeEthernetBackbone::eeActuationZoneClockSyncOut;
    expose vehicleNetworkEERealization::eeEthernetBackbone::eeOtherZoneClockSyncOut;
    expose vehicleNetworkEERealization::eeEthernetBackbone::eeActuationZoneIdentityIn;
    expose vehicleNetworkEERealization::eeEthernetBackbone::eeOtherZoneIdentityIn;
    expose vehicleNetworkEERealization::eeEthernetBackbone::eeIdentityPacketOut;
    expose vehicleNetworkEERealization::eeActuationZoneController;
    expose vehicleNetworkEERealization::eeActuationZoneController::eePacketIn;
    expose vehicleNetworkEERealization::eeActuationZoneController::eeClockSyncIn;
    expose vehicleNetworkEERealization::eeActuationZoneController::eeFrameOut;
    expose vehicleNetworkEERealization::eeActuationZoneController::eeCanClockSyncOut;
    expose vehicleNetworkEERealization::eeActuationZoneController::eeZoneBusIdentityIn;
    expose vehicleNetworkEERealization::eeActuationZoneController::eeBackboneIdentityOut;
    expose vehicleNetworkEERealization::eeOtherZoneController;
    expose vehicleNetworkEERealization::eeOtherZoneController::eeBackgroundIn;
    expose vehicleNetworkEERealization::eeOtherZoneController::eeClockSyncIn;
    expose vehicleNetworkEERealization::eeOtherZoneController::eeBackgroundOut;
    expose vehicleNetworkEERealization::eeOtherZoneController::eeBackboneIdentityOut;
    expose vehicleNetworkEERealization::eeOtherZoneController::eeZoneBusAttachment;
    expose vehicleNetworkEERealization::eeActuationZoneCANFDBus;
    expose vehicleNetworkEERealization::eeActuationZoneCANFDBus::eeFrameIn;
    expose vehicleNetworkEERealization::eeActuationZoneCANFDBus::eeFrameOut;
    expose vehicleNetworkEERealization::eeActuationZoneCANFDBus::eeClockSyncIn;
    expose vehicleNetworkEERealization::eeActuationZoneCANFDBus::eeClockSyncOut;
    expose vehicleNetworkEERealization::eeActuationZoneCANFDBus::eeIdentityFrameIn;
    expose vehicleNetworkEERealization::eeActuationZoneCANFDBus::eeIdentityFrameOut;
    expose vehicleNetworkEERealization::eeOtherZoneCANFDBus;
    expose vehicleNetworkEERealization::eeOtherZoneCANFDBus::eeZoneControllerAttachment;
    expose vehicleNetworkEERealization::eeDirectCANFDLink;
    expose vehicleNetworkEERealization::eeDirectCANFDLink::eeFrameIn;
    expose vehicleNetworkEERealization::eeDirectCANFDLink::eeFrameOut;
    expose vehicleNetworkEERealization::eeDirectCANFDLink::eeClockSyncIn;
    expose vehicleNetworkEERealization::eeDirectCANFDLink::eeClockSyncOut;
    expose vehicleNetworkEERealization::eeDirectCANFDLink::eeIdentityFrameIn;
    expose vehicleNetworkEERealization::eeDirectCANFDLink::eeIdentityFrameOut;
    expose vehicleNetworkEERealization::eeActuationECU;
    expose vehicleNetworkEERealization::eeActuationECU::eeZoneBusFrameIn;
    expose vehicleNetworkEERealization::eeActuationECU::eeDirectLinkFrameIn;
    expose vehicleNetworkEERealization::eeActuationECU::eeZoneBusClockSyncIn;
    expose vehicleNetworkEERealization::eeActuationECU::eeDirectLinkClockSyncIn;
    expose vehicleNetworkEERealization::eeActuationECU::eeAppliedCommandOut;
    expose vehicleNetworkEERealization::eeActuationECU::eeZoneBusIdentityOut;
    expose vehicleNetworkEERealization::eeActuationECU::eeDirectLinkIdentityOut;
    expose vehicleNetworkEERealization::eeActuatedVehicle;
    expose vehicleNetworkEERealization::eeActuatedVehicle::eeAppliedCommandIn;
    expose vehicleNetworkEERealization::eeNonActuationDestination;
    expose vehicleNetworkEERealization::eeNonActuationDestination::eeBackgroundIn;
    expose vehicleNetworkEERealization::eeBackbonePacketFromCentralComputer;
    expose vehicleNetworkEERealization::eeBackbonePacketToActuationZone;
    expose vehicleNetworkEERealization::eeZoneBusFrameFromZoneController;
    expose vehicleNetworkEERealization::eeZoneBusFrameToActuationECU;
    expose vehicleNetworkEERealization::eeDirectLinkFrameFromCentralComputer;
    expose vehicleNetworkEERealization::eeDirectLinkFrameToActuationECU;
    expose vehicleNetworkEERealization::eeBackboneBackgroundFromCentralComputer;
    expose vehicleNetworkEERealization::eeBackboneBackgroundToOtherZone;
    expose vehicleNetworkEERealization::eeBackgroundToNonActuationDestination;
    expose vehicleNetworkEERealization::eeBackboneClockSyncFromCentralComputer;
    expose vehicleNetworkEERealization::eeBackboneClockSyncToActuationZone;
    expose vehicleNetworkEERealization::eeBackboneClockSyncToOtherZone;
    expose vehicleNetworkEERealization::eeZoneBusClockSyncFromZoneController;
    expose vehicleNetworkEERealization::eeZoneBusClockSyncToActuationECU;
    expose vehicleNetworkEERealization::eeDirectLinkClockSyncFromCentralComputer;
    expose vehicleNetworkEERealization::eeDirectLinkClockSyncToActuationECU;
    expose vehicleNetworkEERealization::eeZoneBusIdentityFromActuationECU;
    expose vehicleNetworkEERealization::eeZoneBusIdentityToZoneController;
    expose vehicleNetworkEERealization::eeBackboneIdentityFromActuationZone;
    expose vehicleNetworkEERealization::eeBackboneIdentityFromOtherZone;
    expose vehicleNetworkEERealization::eeBackboneIdentityToCentralComputer;
    expose vehicleNetworkEERealization::eeDirectLinkIdentityFromActuationECU;
    expose vehicleNetworkEERealization::eeDirectLinkIdentityToCentralComputer;
    expose vehicleNetworkEERealization::eeAppliedCommandToVehicle;
    expose vehicleNetworkEERealization::eeOtherZoneBusOnZoneController;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::InterfaceUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    render asInterconnectionDiagram;
  }
}
