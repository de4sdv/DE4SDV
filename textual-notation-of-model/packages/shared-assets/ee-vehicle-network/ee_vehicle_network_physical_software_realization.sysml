// E/E vehicle-network physical software realization (SAF Physical Domain,
// ADR 0030): node communication and the actuation application interface.
// Mapping short names remain stable across changes of responsibility.
//
// Refactor-equivalence provenance (ADR 0029): consolidated by inspection from
// INC-EE-001 (BL-EE-001-P11, commit 95d63671) and INC-EE-002 (BL-EE-002-P11,
// commit eb23f669) anchored at tag baseline/pre-mbple-consolidation-2026-12
// (commit 1ff71fdc) and configuration-management/baselines/bl-ee-001-p11.md
// and bl-ee-002-p11.md. Retained verdicts stay bound to their executed
// pre-refactor commits; no fresh runtime execution is claimed here.

package DE4SDV_VehicleNetworkPhysicalSoftwareRealization {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_MethodProcess::SystemToSoftwareSignalMappingCandidate;
  private import DE4SDV_MethodProcess::LogicalToSoftwareSignalMappingRecord;
  private import DE4SDV_MethodProcess::SignalMappingDisposition;
  private import DE4SDV_TraceVocabulary::PhysicalSoftwareRealization;
  private import DE4SDV_TraceVocabulary::SoftwareToNodeAssignment;
  private import DE4SDV_ExecutionEnvironments::ExecutionRuntime;
  private import DE4SDV_SDVPlatformStack::OSPlatformLayer;
  private import DE4SDV_SDVPlatformStack::EclipseSCORE;
  private import DE4SDV_DriverAssistancePhysicalSoftwareRealization::DrivingCommandEventPayload;
  private import DE4SDV_DriverAssistancePhysicalSoftwareRealization::DrivingCommandEventOut;
  private import DE4SDV_VehicleNetworkSystem::VehicleNetworkSystem;
  private import DE4SDV_VehicleNetworkFunctionalArchitecture::EEActuationOutput;
  private import DE4SDV_VehicleNetworkLogicalArchitecture::VehicleNetworkLogicalSystem;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::vehicleNetworkEERealization;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EEBoundaryCommandIn;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EEBoundaryCompetingTrafficIn;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EECommandPacketOut;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EECommandPacketIn;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EECommandFrameOut;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EECommandFrameIn;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EEBackgroundFrameOut;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EEBackgroundFrameIn;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EEEthernetClockSyncOut;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EEEthernetClockSyncIn;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EECanClockSyncOut;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EECanClockSyncIn;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EENodeIdentityPacketOut;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EENodeIdentityPacketIn;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EENodeIdentityFrameOut;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::EENodeIdentityFrameIn;
  private import DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_Acceleration;
  private import DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_SteeringAngle;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  // Software-contract items and ports added by this package

  item def EESwIdentityReady {
    doc /*
     * Local startup readiness signal on the central computer (REQ-EE-023).
     * EENetworkIdentityRecorderService collects startup identity reports
     * from all three remote compute nodes and writes the timed network
     * identity record file. Once flushed, it releases this signal so
     * EENetworkGatewayService can take the run's first driving command.
     * Local process coordination, no vehicle signal
     * (MAP-EE-SW-IDENTITY-READBACK).
     */
  }

  item def EESwLocalClockReading {
    doc /*
     * Node-local synchronized clock reading supplied by a node's
     * clock-synchronization software (REQ-EE-018, REQ-EE-019). On the central
     * computer, it gives the synchronized take time for carriage-delay bounds
     * (REQ-EE-016). On the bench, host wall-clock and simulation time stand in
     * at 1:1. On the actuation ECU, it gives the synchronized arrival time for
     * checking command issue-time age across [-5 ms, +100 ms]. Monotonic
     * elapsed local time stays separate for stop-response absence tracking
     * (REQ-EE-022). Protocol timing metadata, no vehicle signal.
     */
  }

  item def EESwActuatorMotionSetpoint :> EEActuationOutput {
    doc /*
     * Applied motion set-points crossing ActuatorOutputAdapter to smart
     * low-level vehicle actuators. They carry steering angle and acceleration
     * from the last valid driving command. In a stop response, they carry
     * 4 m/s² deceleration with held steering angle, or 0° before any valid
     * command (REQ-EE-022). Beside the inherited phase 6 quantities, two
     * attributes carry DE4SDV_VSS_Extensions command signals.
     * eeSwSteeringAngleSignal holds steering angle in degrees, positive
     * to the left. eeSwAccelerationSignal holds acceleration in m/s²,
     * negative to decelerate. Carries no detection part and needs no vehicle
     * speed input (MAP-EE-SW-ACTUATION-OUTPUT-HAL).
     */
    attribute eeSwSteeringAngleSignal : Vehicle_ADAS_Driving_Command_SteeringAngle;
    attribute eeSwAccelerationSignal : Vehicle_ADAS_Driving_Command_Acceleration;
  }

  port def EESwIdentityReadyOut {
    doc /*
     * Startup readiness output leaving EENetworkIdentityRecorderService
     * once the timed network identity record file is flushed.
     */
    out item eeSwIdentityReady : EESwIdentityReady;
  }

  port def EESwIdentityReadyIn {
    doc /*
     * Startup readiness input gating EENetworkGatewayService before it
     * takes a run's first driving command.
     */
    in item eeSwIdentityReady : EESwIdentityReady;
  }

  port def EESwLocalClockReadingOut {
    doc /*
     * Node-local synchronized clock reading leaving a node's
     * clock-synchronization software.
     */
    out item eeSwLocalClockReading : EESwLocalClockReading;
  }

  port def EESwLocalClockReadingIn {
    doc /*
     * Node-local synchronized clock reading entering gateway or actuation
     * control software on the same compute node.
     */
    in item eeSwLocalClockReading : EESwLocalClockReading;
  }

  port def EESwActuatorSetpointOut {
    doc /*
     * Applied motion set-points leaving ActuationCommandSupervisor or
     * ActuatorOutputAdapter toward smart low-level vehicle actuators.
     */
    out item eeSwActuatorSetpoint : EESwActuatorMotionSetpoint;
  }

  port def EESwActuatorSetpointIn {
    doc /*
     * Applied motion set-points entering ActuatorOutputAdapter or smart
     * low-level vehicle actuators.
     */
    in item eeSwActuatorSetpoint : EESwActuatorMotionSetpoint;
  }

  // Protocol and actuator adapters

  part def CentralNetworkAdapter {
    doc /*
     * Maps service messages to IEEE 1722, VLAN priorities and the direct
     * CAN FD channel. It uses platform Ethernet timestamps and device I/O.
     * Command bytes, background traffic, clock packets and startup identity
     * pass unchanged. It does not recompute detection fields (REQ-EE-020).
     */
    port eeSwCentralAdapterBackboneCmdTxIn : EECommandPacketIn;
    port eeSwCentralAdapterBackboneCmdTxOut : EECommandPacketOut;
    port eeSwCentralAdapterBackboneBgTxIn : EEBackgroundFrameIn;
    port eeSwCentralAdapterBackboneBgTxOut : EEBackgroundFrameOut;
    port eeSwCentralAdapterBackboneClkTxIn : EEEthernetClockSyncIn;
    port eeSwCentralAdapterBackboneClkTxOut : EEEthernetClockSyncOut;
    port eeSwCentralAdapterDirectCmdTxIn : EECommandFrameIn;
    port eeSwCentralAdapterDirectCmdTxOut : EECommandFrameOut;
    port eeSwCentralAdapterDirectClkTxIn : EECanClockSyncIn;
    port eeSwCentralAdapterDirectClkTxOut : EECanClockSyncOut;
    port eeSwCentralAdapterBackboneIdRxIn : EENodeIdentityPacketIn;
    port eeSwCentralAdapterBackboneIdRxOut : EENodeIdentityPacketOut;
    port eeSwCentralAdapterDirectIdRxIn : EENodeIdentityFrameIn;
    port eeSwCentralAdapterDirectIdRxOut : EENodeIdentityFrameOut;
  }

  part def ActuationZoneNetworkAdapter {
    doc /*
     * Carries backbone packets and zone CAN FD frames through the platform
     * interfaces. The command gateway unpacks commands. The time gateway
     * converts between the two clock protocols. This adapter does neither.
     */
    port eeSwActZoneAdapterBackboneCmdRxIn : EECommandPacketIn;
    port eeSwActZoneAdapterBackboneCmdRxOut : EECommandPacketOut;
    port eeSwActZoneAdapterBusCmdTxIn : EECommandFrameIn;
    port eeSwActZoneAdapterBusCmdTxOut : EECommandFrameOut;
    port eeSwActZoneAdapterBackboneClkRxIn : EEEthernetClockSyncIn;
    port eeSwActZoneAdapterBackboneClkRxOut : EEEthernetClockSyncOut;
    port eeSwActZoneAdapterBusClkTxIn : EECanClockSyncIn;
    port eeSwActZoneAdapterBusClkTxOut : EECanClockSyncOut;
    port eeSwActZoneAdapterBusIdRxIn : EENodeIdentityFrameIn;
    port eeSwActZoneAdapterBusIdRxOut : EENodeIdentityFrameOut;
    port eeSwActZoneAdapterBackboneIdTxIn : EENodeIdentityPacketIn;
    port eeSwActZoneAdapterBackboneIdTxOut : EENodeIdentityPacketOut;
  }

  part def NonActuationZoneNetworkAdapter {
    doc /*
     * Carries background frames, startup identity and IEEE 802.1AS packets
     * through the platform Ethernet interface. The attached CAN FD bus is
     * idle. No driving command enters this controller (REQ-EE-013).
     */
    port eeSwNonActuationZoneAdapterBackboneBgRxIn : EEBackgroundFrameIn;
    port eeSwNonActuationZoneAdapterBackboneBgRxOut : EEBackgroundFrameOut;
    port eeSwNonActuationZoneAdapterSinkBgTxIn : EEBackgroundFrameIn;
    port eeSwNonActuationZoneAdapterSinkBgTxOut : EEBackgroundFrameOut;
    port eeSwNonActuationZoneAdapterBackboneClkRxIn : EEEthernetClockSyncIn;
    port eeSwNonActuationZoneAdapterBackboneClkRxOut : EEEthernetClockSyncOut;
    port eeSwNonActuationZoneAdapterBackboneIdTxIn : EENodeIdentityPacketIn;
    port eeSwNonActuationZoneAdapterBackboneIdTxOut : EENodeIdentityPacketOut;
  }

  part def ActuationNetworkAdapter {
    doc /*
     * Routes CAN FD commands, time frames and startup identity on the active
     * zone or direct link. It uses platform CAN access. The supervisor checks
     * commands and the CanTSyn client interprets time frames.
     */
    port eeSwActAdapterZoneCmdRxIn : EECommandFrameIn;
    port eeSwActAdapterZoneCmdRxOut : EECommandFrameOut;
    port eeSwActAdapterDirectCmdRxIn : EECommandFrameIn;
    port eeSwActAdapterDirectCmdRxOut : EECommandFrameOut;
    port eeSwActAdapterZoneClkRxIn : EECanClockSyncIn;
    port eeSwActAdapterZoneClkRxOut : EECanClockSyncOut;
    port eeSwActAdapterDirectClkRxIn : EECanClockSyncIn;
    port eeSwActAdapterDirectClkRxOut : EECanClockSyncOut;
    port eeSwActAdapterZoneIdTxIn : EENodeIdentityFrameIn;
    port eeSwActAdapterZoneIdTxOut : EENodeIdentityFrameOut;
    port eeSwActAdapterDirectIdTxIn : EENodeIdentityFrameIn;
    port eeSwActAdapterDirectIdTxOut : EENodeIdentityFrameOut;
  }

  part def ActuatorOutputAdapter {
    doc /*
     * Delivers the supervisor's motion set-points to the smart actuators
     * through platform device access. It returns no vehicle speed or other
     * sensor data and makes no control decision.
     */
    port eeSwActOutAdapterIn : EESwActuatorSetpointIn;
    port eeSwActOutAdapterOut : EESwActuatorSetpointOut;
  }

  // The ten single-responsibility software elements

  part def EENetworkIdentityRecorderService {
    doc /*
     * Carries identityRecorder on the central computer as a standalone
     * Eclipse S-CORE service on the main-side OS (REQ-EE-023). It starts
     * before EENetworkGatewayService takes any driving command. It
     * collects pre-run startup identity reports from all three remote compute
     * nodes through CentralNetworkAdapter. It combines them with central
     * build commit, source diff, shaping, clock and route configuration
     * SHA-256 digests and external runtime settings. It writes the timed
     * network identity record file as a System 1 self-report that System 2
     * only reads. Once flushed, it releases EESwIdentityReady to
     * EENetworkGatewayService. The vehicle assigns it to centralComputer via
     * SoftwareToNodeAssignment.
     */
    port eeSwRecBackboneIdIn : EENodeIdentityPacketIn;
    port eeSwRecDirectIdIn : EENodeIdentityFrameIn;
    port eeSwRecReadyOut : EESwIdentityReadyOut;
  }

  part def EENetworkGatewayService {
    doc /*
     * Carries commandCarrier on the central computer as an Eclipse
     * S-CORE mw::com gateway service on the main-side OS. After receiving
     * EESwIdentityReady, it takes each DrivingCommandEventPayload solely
     * from the Eclipse S-CORE path (REQ-EE-012). It reads synchronized take
     * time from EECentralClockSyncService for carriage-delay bounds
     * (REQ-EE-016). It builds one 24-byte EECommandFrame unchanged with
     * no vehicle signal broker and no recomputed detection part (REQ-EE-020).
     * By route configuration, it sends either a high-priority VLAN PCP
     * EECommandPacket onto the Ethernet backbone or an
     * EECommandFrame onto the direct link (REQ-EE-014, REQ-EE-016,
     * REQ-EE-017). The vehicle assigns it to centralComputer via
     * SoftwareToNodeAssignment.
     */
    port eeSwGwReadyIn : EESwIdentityReadyIn;
    port eeSwGwScoreCmdIn : EEBoundaryCommandIn;
    port eeSwGwLocalClockIn : EESwLocalClockReadingIn;
    port eeSwGwBackboneCmdOut : EECommandPacketOut;
    port eeSwGwDirectCmdOut : EECommandFrameOut;
  }

  part def EEBackgroundTrafficService {
    doc /*
     * Carries backgroundCarrier on the central computer as a separate
     * non-safety service on the main-side OS (REQ-EE-013, REQ-EE-015). It
     * takes competing bulk-burst and steady Ethernet frames from external
     * vehicle-domain applications at eeSwBgBoundaryIn. It tags each frame
     * in the lower-priority IEEE 802.1Q VLAN PCP best-effort class and hands
     * it to CentralNetworkAdapter for the Ethernet backbone. It connects to
     * neither driving-command carriage nor clock synchronization. The vehicle
     * assigns it to centralComputer via SoftwareToNodeAssignment.
     */
    port eeSwBgBoundaryIn : EEBoundaryCompetingTrafficIn;
    port eeSwBgBackboneOut : EEBackgroundFrameOut;
  }

  part def EECentralClockSyncService {
    doc /*
     * Carries clockSynchronizer on the central computer on the
     * main-side OS (REQ-EE-011, REQ-EE-018). It acts as IEEE 802.1AS (gPTP)
     * Ethernet Grandmaster and direct CAN FD CanTSyn Time Master. It sends
     * high-priority VLAN PCP EEEthernetClockSyncPacket messages over the
     * Ethernet backbone and EECanClockSyncFrame messages over the direct
     * CAN FD link through CentralNetworkAdapter. It also supplies local
     * synchronized EESwLocalClockReading values to
     * EENetworkGatewayService. The vehicle assigns it to centralComputer via
     * SoftwareToNodeAssignment.
     */
    port eeSwCentralClkBackboneOut : EEEthernetClockSyncOut;
    port eeSwCentralClkDirectOut : EECanClockSyncOut;
    port eeSwCentralClkLocalOut : EESwLocalClockReadingOut;
  }

  part def ZoneCommandGateway {
    doc /*
     * Carries commandCarrier on the actuation zone controller above
     * its referenced ExecutionRuntime and ActuationZoneNetworkAdapter. It takes
     * each high-priority EECommandPacket from the Ethernet backbone and
     * unpacks the carried EECommandFrame onto the zone CAN FD bus
     * unchanged (REQ-EE-014, REQ-EE-020). It repacks nothing, computes no
     * detection part anew and receives zero competing background frames
     * (REQ-EE-013). At startup before the first command, it builds this node's
     * combined startup identity frame covering gateway and co-located
     * clock-sync software and configuration. It encapsulates that frame and,
     * on the zone route, the actuation ECU's frame. It sends those
     * high-priority VLAN PCP EENodeIdentityPacket messages toward the
     * central computer (REQ-EE-023). Assigned to
     * eeActuationZoneController via SoftwareToNodeAssignment.
     */
    port eeSwActZoneGatewayCmdIn : EECommandPacketIn;
    port eeSwActZoneGatewayFrameOut : EECommandFrameOut;
    port eeSwActZoneGatewayBusIdIn : EENodeIdentityFrameIn;
    port eeSwActZoneGatewayBackboneIdOut : EENodeIdentityPacketOut;
  }

  part def EthernetToCanTimeSynchronizationGateway {
    doc /*
     * Carries clockSynchronizer on the actuation zone controller above
     * its referenced ExecutionRuntime and ActuationZoneNetworkAdapter
     * (REQ-EE-011, REQ-EE-018). In shaped or direct-route runs without link
     * loss, a 300 ms delay fault or clock-offset injection, it follows
     * IEEE 802.1AS from the Ethernet backbone. That holds local clock offset
     * within 5 ms in magnitude of wall-clock time. It acts as zone CAN FD
     * CanTSyn Time Master, sending EECanClockSyncFrame messages across
     * ActuationZoneNetworkAdapter to the actuation ECU. Its build and
     * IEEE 802.1AS and CanTSyn configuration identity reports through the
     * co-located command gateway at startup (REQ-EE-023). Assigned to
     * eeActuationZoneController via SoftwareToNodeAssignment.
     */
    port eeSwActZoneGatewayClkIn : EEEthernetClockSyncIn;
    port eeSwActZoneGatewayCanClkOut : EECanClockSyncOut;
  }

  part def NonActuationTrafficForwarder {
    doc /*
     * Carries backgroundCarrier on the non-actuation zone controller above
     * its referenced ExecutionRuntime and NonActuationZoneNetworkAdapter (REQ-EE-013,
     * REQ-EE-015). It takes lower-priority competing background Ethernet
     * frames from the backbone and hands them across the non-actuation
     * boundary to the non-actuation sink. It receives zero driving commands
     * and exchanges zero items on its CAN FD bus. At startup before the first
     * command, it sends this node's combined high-priority VLAN PCP
     * EENodeIdentityPacket over the Ethernet backbone (REQ-EE-023). That
     * identity covers both background and co-located clock-sync software and
     * configuration. Assigned to eeNonActuationZoneController via
     * SoftwareToNodeAssignment.
     */
    port eeSwNonActuationZoneClientBgIn : EEBackgroundFrameIn;
    port eeSwNonActuationZoneClientBgOut : EEBackgroundFrameOut;
    port eeSwNonActuationZoneClientBackboneIdOut : EENodeIdentityPacketOut;
  }

  part def EthernetTimeSynchronizationClient {
    doc /*
     * Carries clockSynchronizer on the non-actuation zone controller above
     * its referenced ExecutionRuntime and NonActuationZoneNetworkAdapter (REQ-EE-011,
     * REQ-EE-018). In shaped or direct-route runs without link loss, a 300 ms
     * delay fault or clock-offset injection, it follows IEEE 802.1AS from the
     * Ethernet backbone. That holds local clock offset within 5 ms in
     * magnitude of wall-clock time. Its build and IEEE 802.1AS configuration
     * identity reports through the co-located traffic forwarder at startup
     * (REQ-EE-023). Assigned to eeNonActuationZoneController via
     * SoftwareToNodeAssignment.
     */
    port eeSwNonActuationZoneClientClockIn : EEEthernetClockSyncIn;
  }

  part def ActuationCommandSupervisor {
    doc /*
     * Carries actuationEnd on the actuation ECU above
     * the shared ECU runtime. At startup before the first command, it sends
     * this node's combined EENodeIdentityFrame on the active CAN FD route
     * (REQ-EE-023). That identity covers both actuation control and co-located
     * CanTSyn clock-sync software and configuration. For each incoming
     * EECommandFrame, it reads local synchronized time from
     * CanTimeSynchronizationClient. It checks CRC-32, sequence count and
     * issue-time age across [-5 ms, +100 ms] without computing any detection
     * part anew (REQ-EE-019 to REQ-EE-021). Valid commands update
     * EESwActuatorMotionSetpoint at ActuatorOutputAdapter immediately
     * while absence stays within 200 ms. It gives nothing before the first
     * valid command and ignores invalid frames. It tracks valid-command
     * absence on monotonic elapsed local time independent of synchronized
     * clock-offset steps. Once more than 200 ms of simulation time pass with
     * no valid command, it latches the 4 m/s² stop response by 300 ms
     * (REQ-EE-022). The vehicle assigns this supervisor to eeActuationECU.
     */
    port eeSwActControlZoneCmdIn : EECommandFrameIn;
    port eeSwActControlDirectCmdIn : EECommandFrameIn;
    port eeSwActControlLocalClockIn : EESwLocalClockReadingIn;
    port eeSwActControlZoneIdOut : EENodeIdentityFrameOut;
    port eeSwActControlDirectIdOut : EENodeIdentityFrameOut;
    port eeSwActControlAppliedOut : EESwActuatorSetpointOut;
  }

  part def CanTimeSynchronizationClient {
    doc /*
     * Carries clockSynchronizer on the actuation ECU above
     * its referenced ExecutionRuntime and ActuationNetworkAdapter (REQ-EE-011,
     * REQ-EE-018). It follows CanTSyn Sync and Follow-Up frames on the active
     * CAN FD link. Local clock offset stays within 5 ms in magnitude of
     * wall-clock time. That holds in shaped or direct-route runs without link
     * loss, a 300 ms delay fault or clock-offset injection. It supplies
     * synchronized EESwLocalClockReading values to
     * ActuationCommandSupervisor for command age checking, including
     * under System 2 SC-EE-011 clock-offset injection. Its build and CanTSyn
     * configuration identity reports through the co-located command
     * supervisor at startup (REQ-EE-023). Assigned to eeActuationECU via
     * SoftwareToNodeAssignment.
     */
    port eeSwActClkZoneIn : EECanClockSyncIn;
    port eeSwActClkDirectIn : EECanClockSyncIn;
    port eeSwActClockReadingOut : EESwLocalClockReadingOut;
  }

  // Network software by node and the actuation application

  part def CentralComputerNetworkSoftware {
    doc /*
     * Only the central computer's network services and protocol adapter.
     * The vehicle binds the OS reference to the central platform role.
     * The S-CORE reference is a candidate for command ingress, not a
     * middleware choice for all products.
     */
    port eeSwCentralCmdIn : EEBoundaryCommandIn;
    port eeSwCentralBgIn : EEBoundaryCompetingTrafficIn;
    port eeSwCentralBackboneCmdOut : EECommandPacketOut;
    port eeSwCentralBackboneBgOut : EEBackgroundFrameOut;
    port eeSwCentralBackboneClkOut : EEEthernetClockSyncOut;
    port eeSwCentralDirectCmdOut : EECommandFrameOut;
    port eeSwCentralDirectClkOut : EECanClockSyncOut;
    port eeSwCentralBackboneIdIn : EENodeIdentityPacketIn;
    port eeSwCentralDirectIdIn : EENodeIdentityFrameIn;
    ref part eeSwCentralOS : OSPlatformLayer;
    ref part eeSwCentralSCORE : EclipseSCORE;
    part centralNetworkAdapter : CentralNetworkAdapter;
    part eeNetworkIdentityRecorderService : EENetworkIdentityRecorderService;
    part eeNetworkGatewayService : EENetworkGatewayService;
    part eeBackgroundTrafficService : EEBackgroundTrafficService;
    part eeCentralClockSyncService : EECentralClockSyncService;

    bind eeSwCentralCmdIn = eeNetworkGatewayService.eeSwGwScoreCmdIn;
    bind eeSwCentralBgIn = eeBackgroundTrafficService.eeSwBgBoundaryIn;
    bind eeSwCentralBackboneCmdOut = centralNetworkAdapter.eeSwCentralAdapterBackboneCmdTxOut;
    bind eeSwCentralBackboneBgOut = centralNetworkAdapter.eeSwCentralAdapterBackboneBgTxOut;
    bind eeSwCentralBackboneClkOut = centralNetworkAdapter.eeSwCentralAdapterBackboneClkTxOut;
    bind eeSwCentralDirectCmdOut = centralNetworkAdapter.eeSwCentralAdapterDirectCmdTxOut;
    bind eeSwCentralDirectClkOut = centralNetworkAdapter.eeSwCentralAdapterDirectClkTxOut;
    bind eeSwCentralBackboneIdIn = centralNetworkAdapter.eeSwCentralAdapterBackboneIdRxIn;
    bind eeSwCentralDirectIdIn = centralNetworkAdapter.eeSwCentralAdapterDirectIdRxIn;

    connection eeSwIdentityReadyGate
      connect eeNetworkIdentityRecorderService.eeSwRecReadyOut to eeNetworkGatewayService.eeSwGwReadyIn;
    connection eeSwCentralLocalClockToGateway
      connect eeCentralClockSyncService.eeSwCentralClkLocalOut to eeNetworkGatewayService.eeSwGwLocalClockIn;
    connection eeSwGwToBackboneAdapter
      connect eeNetworkGatewayService.eeSwGwBackboneCmdOut to centralNetworkAdapter.eeSwCentralAdapterBackboneCmdTxIn;
    connection eeSwGwToDirectAdapter
      connect eeNetworkGatewayService.eeSwGwDirectCmdOut to centralNetworkAdapter.eeSwCentralAdapterDirectCmdTxIn;
    connection eeSwBgToBackboneAdapter
      connect eeBackgroundTrafficService.eeSwBgBackboneOut to centralNetworkAdapter.eeSwCentralAdapterBackboneBgTxIn;
    connection eeSwClkToBackboneAdapter
      connect eeCentralClockSyncService.eeSwCentralClkBackboneOut to centralNetworkAdapter.eeSwCentralAdapterBackboneClkTxIn;
    connection eeSwClkToDirectAdapter
      connect eeCentralClockSyncService.eeSwCentralClkDirectOut to centralNetworkAdapter.eeSwCentralAdapterDirectClkTxIn;
    connection eeSwBackboneIdFromAdapter
      connect centralNetworkAdapter.eeSwCentralAdapterBackboneIdRxOut to eeNetworkIdentityRecorderService.eeSwRecBackboneIdIn;
    connection eeSwDirectIdFromAdapter
      connect centralNetworkAdapter.eeSwCentralAdapterDirectIdRxOut to eeNetworkIdentityRecorderService.eeSwRecDirectIdIn;
  }

  part def ActuationZoneNetworkSoftware {
    doc /*
     * Forwards commands from Ethernet to CAN FD and distributes time on
     * the zone bus. Its controller is distinct from the actuation ECU.
     */
    port eeSwActZoneBackboneCmdIn : EECommandPacketIn;
    port eeSwActZoneBusCmdOut : EECommandFrameOut;
    port eeSwActZoneBackboneClkIn : EEEthernetClockSyncIn;
    port eeSwActZoneBusClkOut : EECanClockSyncOut;
    port eeSwActZoneBusIdIn : EENodeIdentityFrameIn;
    port eeSwActZoneBackboneIdOut : EENodeIdentityPacketOut;
    ref part eeSwActZoneRuntime : ExecutionRuntime;
    part actuationZoneNetworkAdapter : ActuationZoneNetworkAdapter;
    part zoneCommandGateway : ZoneCommandGateway;
    part ethernetToCanTimeGateway : EthernetToCanTimeSynchronizationGateway;

    bind eeSwActZoneBackboneCmdIn = actuationZoneNetworkAdapter.eeSwActZoneAdapterBackboneCmdRxIn;
    bind eeSwActZoneBusCmdOut = actuationZoneNetworkAdapter.eeSwActZoneAdapterBusCmdTxOut;
    bind eeSwActZoneBackboneClkIn = actuationZoneNetworkAdapter.eeSwActZoneAdapterBackboneClkRxIn;
    bind eeSwActZoneBusClkOut = actuationZoneNetworkAdapter.eeSwActZoneAdapterBusClkTxOut;
    bind eeSwActZoneBusIdIn = actuationZoneNetworkAdapter.eeSwActZoneAdapterBusIdRxIn;
    bind eeSwActZoneBackboneIdOut = actuationZoneNetworkAdapter.eeSwActZoneAdapterBackboneIdTxOut;

    connection eeSwActZoneCmdFromAdapter
      connect actuationZoneNetworkAdapter.eeSwActZoneAdapterBackboneCmdRxOut to zoneCommandGateway.eeSwActZoneGatewayCmdIn;
    connection eeSwActZoneFrameToAdapter
      connect zoneCommandGateway.eeSwActZoneGatewayFrameOut to actuationZoneNetworkAdapter.eeSwActZoneAdapterBusCmdTxIn;
    connection eeSwActZoneClkFromAdapter
      connect actuationZoneNetworkAdapter.eeSwActZoneAdapterBackboneClkRxOut to ethernetToCanTimeGateway.eeSwActZoneGatewayClkIn;
    connection eeSwActZoneCanClkToAdapter
      connect ethernetToCanTimeGateway.eeSwActZoneGatewayCanClkOut to actuationZoneNetworkAdapter.eeSwActZoneAdapterBusClkTxIn;
    connection eeSwActZoneBusIdFromAdapter
      connect actuationZoneNetworkAdapter.eeSwActZoneAdapterBusIdRxOut to zoneCommandGateway.eeSwActZoneGatewayBusIdIn;
    connection eeSwActZoneBackboneIdToAdapter
      connect zoneCommandGateway.eeSwActZoneGatewayBackboneIdOut to actuationZoneNetworkAdapter.eeSwActZoneAdapterBackboneIdTxIn;
  }

  part def NonActuationZoneNetworkSoftware {
    doc /*
     * Forwards competing traffic to a separate destination and follows
     * Ethernet time. This role describes the reference traffic path, not
     * a geographic zone or a feature that every vehicle must have.
     */
    port eeSwNonActuationZoneBackboneBgIn : EEBackgroundFrameIn;
    port eeSwNonActuationZoneSinkBgOut : EEBackgroundFrameOut;
    port eeSwNonActuationZoneBackboneClkIn : EEEthernetClockSyncIn;
    port eeSwNonActuationZoneBackboneIdOut : EENodeIdentityPacketOut;
    ref part eeSwNonActuationZoneRuntime : ExecutionRuntime;
    part nonActuationZoneNetworkAdapter : NonActuationZoneNetworkAdapter;
    part nonActuationTrafficForwarder : NonActuationTrafficForwarder;
    part ethernetTimeClient : EthernetTimeSynchronizationClient;

    bind eeSwNonActuationZoneBackboneBgIn = nonActuationZoneNetworkAdapter.eeSwNonActuationZoneAdapterBackboneBgRxIn;
    bind eeSwNonActuationZoneSinkBgOut = nonActuationZoneNetworkAdapter.eeSwNonActuationZoneAdapterSinkBgTxOut;
    bind eeSwNonActuationZoneBackboneClkIn = nonActuationZoneNetworkAdapter.eeSwNonActuationZoneAdapterBackboneClkRxIn;
    bind eeSwNonActuationZoneBackboneIdOut = nonActuationZoneNetworkAdapter.eeSwNonActuationZoneAdapterBackboneIdTxOut;

    connection eeSwNonActuationZoneBgFromAdapter
      connect nonActuationZoneNetworkAdapter.eeSwNonActuationZoneAdapterBackboneBgRxOut to nonActuationTrafficForwarder.eeSwNonActuationZoneClientBgIn;
    connection eeSwNonActuationZoneBgToAdapter
      connect nonActuationTrafficForwarder.eeSwNonActuationZoneClientBgOut to nonActuationZoneNetworkAdapter.eeSwNonActuationZoneAdapterSinkBgTxIn;
    connection eeSwNonActuationZoneClkFromAdapter
      connect nonActuationZoneNetworkAdapter.eeSwNonActuationZoneAdapterBackboneClkRxOut to ethernetTimeClient.eeSwNonActuationZoneClientClockIn;
    connection eeSwNonActuationZoneIdToAdapter
      connect nonActuationTrafficForwarder.eeSwNonActuationZoneClientBackboneIdOut to nonActuationZoneNetworkAdapter.eeSwNonActuationZoneAdapterBackboneIdTxIn;
  }

  part def ActuationECUNetworkSoftware {
    doc /*
     * Receives commands and follows CanTSyn on the selected CAN FD link.
     * The network delivers the command and synchronized time separately.
     * It returns the application's startup identity on the active path.
     */
    port eeSwActZoneCmdIn : EECommandFrameIn;
    port eeSwActDirectCmdIn : EECommandFrameIn;
    port eeSwActZoneClkIn : EECanClockSyncIn;
    port eeSwActDirectClkIn : EECanClockSyncIn;
    port eeSwActZoneIdOut : EENodeIdentityFrameOut;
    port eeSwActDirectIdOut : EENodeIdentityFrameOut;
    port eeSwActZoneCmdOut : EECommandFrameOut;
    port eeSwActDirectCmdOut : EECommandFrameOut;
    port eeSwActLocalClockOut : EESwLocalClockReadingOut;
    port eeSwActZoneIdIn : EENodeIdentityFrameIn;
    port eeSwActDirectIdIn : EENodeIdentityFrameIn;
    ref part eeSwActRuntime : ExecutionRuntime;
    part actuationNetworkAdapter : ActuationNetworkAdapter;
    part canTimeClient : CanTimeSynchronizationClient;

    bind eeSwActZoneCmdIn = actuationNetworkAdapter.eeSwActAdapterZoneCmdRxIn;
    bind eeSwActDirectCmdIn = actuationNetworkAdapter.eeSwActAdapterDirectCmdRxIn;
    bind eeSwActZoneClkIn = actuationNetworkAdapter.eeSwActAdapterZoneClkRxIn;
    bind eeSwActDirectClkIn = actuationNetworkAdapter.eeSwActAdapterDirectClkRxIn;
    bind eeSwActZoneIdOut = actuationNetworkAdapter.eeSwActAdapterZoneIdTxOut;
    bind eeSwActDirectIdOut = actuationNetworkAdapter.eeSwActAdapterDirectIdTxOut;
    bind eeSwActZoneCmdOut = actuationNetworkAdapter.eeSwActAdapterZoneCmdRxOut;
    bind eeSwActDirectCmdOut = actuationNetworkAdapter.eeSwActAdapterDirectCmdRxOut;
    bind eeSwActZoneIdIn = actuationNetworkAdapter.eeSwActAdapterZoneIdTxIn;
    bind eeSwActDirectIdIn = actuationNetworkAdapter.eeSwActAdapterDirectIdTxIn;
    bind eeSwActLocalClockOut = canTimeClient.eeSwActClockReadingOut;

    connection eeSwActZoneClkFromAdapter
      connect actuationNetworkAdapter.eeSwActAdapterZoneClkRxOut to canTimeClient.eeSwActClkZoneIn;
    connection eeSwActDirectClkFromAdapter
      connect actuationNetworkAdapter.eeSwActAdapterDirectClkRxOut to canTimeClient.eeSwActClkDirectIn;
  }

  #PhysicalSoftwareRealization part def ActuationECUSoftwareRealization {
    doc /*
     * The vehicle owns this application. It supervises commands, reports
     * startup identity and supplies actuator set-points. Network software
     * delivers synchronized time for age checks. The platform supplies an
     * independent monotonic timer for absence detection.
     */
    port eeSwActZoneCmdIn : EECommandFrameIn;
    port eeSwActDirectCmdIn : EECommandFrameIn;
    port eeSwActLocalClockIn : EESwLocalClockReadingIn;
    port eeSwActZoneIdOut : EENodeIdentityFrameOut;
    port eeSwActDirectIdOut : EENodeIdentityFrameOut;
    port eeSwActSetpointOut : EESwActuatorSetpointOut;
    ref part applicationRuntime : ExecutionRuntime;
    part actuationCommandSupervisor : ActuationCommandSupervisor;
    part actuatorOutputAdapter : ActuatorOutputAdapter;

    bind eeSwActZoneCmdIn = actuationCommandSupervisor.eeSwActControlZoneCmdIn;
    bind eeSwActDirectCmdIn = actuationCommandSupervisor.eeSwActControlDirectCmdIn;
    bind eeSwActLocalClockIn = actuationCommandSupervisor.eeSwActControlLocalClockIn;
    bind eeSwActZoneIdOut = actuationCommandSupervisor.eeSwActControlZoneIdOut;
    bind eeSwActDirectIdOut = actuationCommandSupervisor.eeSwActControlDirectIdOut;
    bind eeSwActSetpointOut = actuatorOutputAdapter.eeSwActOutAdapterOut;
    connection eeSwActAppliedToOutputAdapter
      connect actuationCommandSupervisor.eeSwActControlAppliedOut to actuatorOutputAdapter.eeSwActOutAdapterIn;
  }

  // Context realizations outside the timed vehicle network boundary

  part def EEScoreCommandContext {
    doc /*
     * Context stand-in for the Eclipse S-CORE command source outside the timed
     * vehicle network boundary on the central computer. It publishes each
     * DrivingCommandEventPayload to EENetworkGatewayService
     * (REQ-EE-012). Carries no logical element and receives no logical
     * allocation. On the bench, a testbed source stands in for it.
     */
    port eeSwScoreSourceOut : DrivingCommandEventOut;
  }

  part def EEBackgroundSourceContext {
    doc /*
     * Context stand-in for external non-safety vehicle-domain applications
     * generating competing background Ethernet traffic outside the timed
     * vehicle network boundary (REQ-EE-015). Carries no logical element and
     * receives no logical allocation. On the bench, a traffic generator stands
     * in for it.
     */
    port eeSwBgSourceOut : EEBackgroundFrameOut;
  }

  part def EESmartVehicleActuatorsContext {
    doc /*
     * Context stand-in for smart low-level steering, drive and brake actuators
     * outside the timed vehicle network boundary. It consumes motion
     * set-points from ActuatorOutputAdapter and sends zero upstream vehicle
     * sensor feedback back. Carries no logical element and
     * receives no logical allocation. On the bench, a testbed vehicle sink
     * stands in for it.
     */
    port eeSwActuatorTargetIn : EESwActuatorSetpointIn;
  }

  part def EENonActuationSinkContext {
    doc /*
     * Context stand-in for the external non-actuation destination outside the
     * timed vehicle network boundary (REQ-EE-013, REQ-EE-015). It consumes
     * competing background Ethernet frames from
     * NonActuationTrafficForwarder and sends nothing back. Carries no
     * logical element and receives no logical allocation. On the bench, a
     * testbed background sink stands in for it.
     */
    port eeSwNonActuationSinkIn : EEBackgroundFrameIn;
  }

  // The timed vehicle network physical software system

  #PhysicalSoftwareRealization part def VehicleNetworkSoftwareRealization :> VehicleNetworkSystem {
    doc /*
     * The network owns the adapters and protocol services for this
     * four-node reference topology. It references the vehicle's actuation
     * application and the platform execution roles. A separate path carries
     * competing traffic. Neither that load nor the choice of two zones
     * prescribes the topology of every product. The bench deploys its own
     * processes; these parts describe the vehicle.
     */
    ref part eeScoreCommandContext : EEScoreCommandContext;
    ref part eeBackgroundSourceContext : EEBackgroundSourceContext;
    part eeCentralSoftware : CentralComputerNetworkSoftware;
    part eeActuationZoneSoftware : ActuationZoneNetworkSoftware;
    part eeNonActuationZoneSoftware : NonActuationZoneNetworkSoftware;
    part eeActuationNetworkSoftware : ActuationECUNetworkSoftware;
    ref part eeActuationSoftware : ActuationECUSoftwareRealization;
    ref part eeSmartVehicleActuatorsContext : EESmartVehicleActuatorsContext;
    ref part eeNonActuationSinkContext : EENonActuationSinkContext;

    // Boundary ingress from S-CORE path and external competing-load applications.
    connection eeSwScoreEventToCentral
      connect eeScoreCommandContext.eeSwScoreSourceOut to eeCentralSoftware.eeSwCentralCmdIn;
    connection eeSwCompetingBgToCentral
      connect eeBackgroundSourceContext.eeSwBgSourceOut to eeCentralSoftware.eeSwCentralBgIn;

    // Downlink driving-command exchanges across node adapters.
    connection eeSwBackboneCmdExchange
      connect eeCentralSoftware.eeSwCentralBackboneCmdOut to eeActuationZoneSoftware.eeSwActZoneBackboneCmdIn;
    connection eeSwZoneBusCmdExchange
      connect eeActuationZoneSoftware.eeSwActZoneBusCmdOut to eeActuationNetworkSoftware.eeSwActZoneCmdIn;
    connection eeSwDirectLinkCmdExchange
      connect eeCentralSoftware.eeSwCentralDirectCmdOut to eeActuationNetworkSoftware.eeSwActDirectCmdIn;

    // Isolated competing background Ethernet exchanges across node adapters.
    connection eeSwBackboneBgExchange
      connect eeCentralSoftware.eeSwCentralBackboneBgOut to eeNonActuationZoneSoftware.eeSwNonActuationZoneBackboneBgIn;
    connection eeSwBgToNonActuationSink
      connect eeNonActuationZoneSoftware.eeSwNonActuationZoneSinkBgOut to eeNonActuationSinkContext.eeSwNonActuationSinkIn;

    // Node clock-synchronization exchanges across all four compute nodes (IEEE 802.1AS and CanTSyn).
    connection eeSwBackboneClkToActZone
      connect eeCentralSoftware.eeSwCentralBackboneClkOut to eeActuationZoneSoftware.eeSwActZoneBackboneClkIn;
    connection eeSwBackboneClkToNonActuationZone
      connect eeCentralSoftware.eeSwCentralBackboneClkOut to eeNonActuationZoneSoftware.eeSwNonActuationZoneBackboneClkIn;
    connection eeSwZoneBusClkToActECU
      connect eeActuationZoneSoftware.eeSwActZoneBusClkOut to eeActuationNetworkSoftware.eeSwActZoneClkIn;
    connection eeSwDirectLinkClkToActECU
      connect eeCentralSoftware.eeSwCentralDirectClkOut to eeActuationNetworkSoftware.eeSwActDirectClkIn;

    // Startup identity readback across all three remote compute nodes before the first command (REQ-EE-023).
    connection eeSwZoneBusIdReadback
      connect eeActuationNetworkSoftware.eeSwActZoneIdOut to eeActuationZoneSoftware.eeSwActZoneBusIdIn;
    connection eeSwBackboneActZoneIdReadback
      connect eeActuationZoneSoftware.eeSwActZoneBackboneIdOut to eeCentralSoftware.eeSwCentralBackboneIdIn;
    connection eeSwBackboneNonActuationZoneIdReadback
      connect eeNonActuationZoneSoftware.eeSwNonActuationZoneBackboneIdOut to eeCentralSoftware.eeSwCentralBackboneIdIn;
    connection eeSwDirectLinkIdReadback
      connect eeActuationNetworkSoftware.eeSwActDirectIdOut to eeCentralSoftware.eeSwCentralDirectIdIn;

    // Only the active channel carries commands and startup identity.
    connection eeSwActZoneCmdToControl
      connect eeActuationNetworkSoftware.eeSwActZoneCmdOut to eeActuationSoftware.eeSwActZoneCmdIn;
    connection eeSwActDirectCmdToControl
      connect eeActuationNetworkSoftware.eeSwActDirectCmdOut to eeActuationSoftware.eeSwActDirectCmdIn;
    connection eeSwActLocalClockToControl
      connect eeActuationNetworkSoftware.eeSwActLocalClockOut to eeActuationSoftware.eeSwActLocalClockIn;
    connection eeSwActZoneIdToNetwork
      connect eeActuationSoftware.eeSwActZoneIdOut to eeActuationNetworkSoftware.eeSwActZoneIdIn;
    connection eeSwActDirectIdToNetwork
      connect eeActuationSoftware.eeSwActDirectIdOut to eeActuationNetworkSoftware.eeSwActDirectIdIn;

    // Only the application supplies set-points to the actuators.
    connection eeSwActuatorSetpointToVehicle
      connect eeActuationSoftware.eeSwActSetpointOut to eeSmartVehicleActuatorsContext.eeSwActuatorTargetIn;
  }

  part vehicleNetworkSoftwareRealization : VehicleNetworkSoftwareRealization {
    doc /*
     * Standalone software usage for subsystem views and allocations.
     * The vehicle assigns its central services and command supervisor.
     */
  }

  // Logical-to-software allocations (allocatedTo)

  allocation eeSwRecorderToIdentityService
    allocate VehicleNetworkLogicalSystem::identityRecorder
    to vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkIdentityRecorderService;
  allocation eeSwCmdCarrierToGatewayService
    allocate VehicleNetworkLogicalSystem::commandCarrier
    to vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkGatewayService;
  allocation eeSwBgCarrierToBackgroundService
    allocate VehicleNetworkLogicalSystem::backgroundCarrier
    to vehicleNetworkSoftwareRealization::eeCentralSoftware::eeBackgroundTrafficService;
  allocation eeSwClockSyncToCentralService
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralClockSyncService;
  allocation eeSwCmdCarrierToZoneGateway
    allocate VehicleNetworkLogicalSystem::commandCarrier
    to vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::zoneCommandGateway;
  allocation eeSwClockSyncToTimeGateway
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::ethernetToCanTimeGateway;
  allocation eeSwBackgroundToTrafficForwarder
    allocate VehicleNetworkLogicalSystem::backgroundCarrier
    to vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationTrafficForwarder;
  allocation eeSwClockSyncToEthernetClient
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::ethernetTimeClient;
  allocation eeSwActuationEndToSupervisor
    allocate VehicleNetworkLogicalSystem::actuationEnd
    to vehicleNetworkSoftwareRealization::eeActuationSoftware::actuationCommandSupervisor;
  allocation eeSwClockSyncToCanClient
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::canTimeClient;

  // Assignments to the two zone controllers and the actuation ECU

  allocation eeAssignActZoneGatewayToActZone : SoftwareToNodeAssignment
    allocate vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::zoneCommandGateway
    to vehicleNetworkEERealization::eeActuationZoneController;
  allocation eeAssignActZoneClockSyncToActZone : SoftwareToNodeAssignment
    allocate vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::ethernetToCanTimeGateway
    to vehicleNetworkEERealization::eeActuationZoneController;
  allocation eeAssignNonActuationZoneBgToNonActuationZone : SoftwareToNodeAssignment
    allocate vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationTrafficForwarder
    to vehicleNetworkEERealization::eeNonActuationZoneController;
  allocation eeAssignNonActuationZoneClockSyncToNonActuationZone : SoftwareToNodeAssignment
    allocate vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::ethernetTimeClient
    to vehicleNetworkEERealization::eeNonActuationZoneController;
  allocation eeAssignActClockSyncToActECU : SoftwareToNodeAssignment
    allocate vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::canTimeClient
    to vehicleNetworkEERealization::eeActuationECU;

  // System-to-software signal mappings covering all ten software elements

  allocation eeSwScoreBoundaryMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::commandCarrier
    to vehicleNetworkSoftwareRealization.eeCentralSoftware.eeNetworkGatewayService.eeSwGwScoreCmdIn {
    item <'MAP-EE-SW-SCORE-BOUNDARY'> eeSwScoreBoundaryMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Driving-command mw::com event entering EENetworkGatewayService
       * from the Eclipse S-CORE path on the central computer (REQ-EE-012,
       * REQ-EE-020).
       */
      attribute :>> semanticSource = "driving command from Eclipse S-CORE entering EENetworkGatewayService, typed by DrivingCommandEventPayload with DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; issueTime, sequenceCount and checkValue are protocol fields, no vehicle signal";
      attribute :>> softwareContractArtifact = "Eclipse S-CORE mw::com subscription contract of EENetworkGatewayService on the central computer, candidate";
      attribute :>> softwareContractMessage = "DrivingCommandEventPayload, one mw::com event per driving command, candidate";
      attribute :>> softwareContractField = "steeringAngle, acceleration, issueTime, sequenceCount, checkValue, exact";
      attribute :>> dataTypeAndUnit = "steeringAngle in degrees (positive left); acceleration in m/s² (negative decelerate); issueTime in seconds on vehicle shared time base (simulation time on the bench); sequenceCount uint32 from 1; checkValue CRC-32";
      attribute :>> timingQualityAndState = "active only after EENetworkIdentityRecorderService releases EESwIdentityReady; reads synchronized take time from EECentralClockSyncService for REQ-EE-016 (on the bench, host wall-clock and simulation time stand in at 1:1)";
      attribute :>> transformationRule = "none: copies all five parts into EECommandFrame unchanged and computes no detection part anew (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target OS/hardware Eclipse S-CORE mw::com subscription once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-012 and REQ-EE-016 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669); System 1 production OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwCentralAdapterTxMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::commandCarrier
    to vehicleNetworkSoftwareRealization.eeCentralSoftware.eeNetworkGatewayService {
    item <'MAP-EE-SW-CENTRAL-HAL-TX'> eeSwCentralAdapterTxMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Outbound command hand-off from EENetworkGatewayService across
       * CentralNetworkAdapter onto the Ethernet backbone or direct CAN FD
       * link.
       */
      attribute :>> semanticSource = "EECommandPacket (high-priority IEEE 802.1Q VLAN PCP) or EECommandFrame carrying DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; encapsulation, VLAN PCP and detection parts are protocol fields, no vehicle signal";
      attribute :>> softwareContractArtifact = "CentralNetworkAdapter transmit interface (IEEE 1722 with VLAN PCP high-priority socket TX and SocketCAN CAN FD TX), candidate";
      attribute :>> softwareContractMessage = "EECommandPacket on the zone route or EECommandFrame on the direct route, candidate";
      attribute :>> softwareContractField = "eeCarriedFrame (eeSteeringAngleSignal, eeAccelerationSignal, issueTime, sequenceCount, checkValue), exact";
      attribute :>> dataTypeAndUnit = "24-byte CAN FD payload bytes plus IEEE 1722 and VLAN PCP headers; signal units as at boundary";
      attribute :>> timingQualityAndState = "one transmission per taken command on the configured route with high-priority strict queuing on Ethernet egress (REQ-EE-016, REQ-EE-017)";
      attribute :>> transformationRule = "route setting selects one outbound channel per run (REQ-EE-013); command frame bytes leave unchanged (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target Ethernet VLAN PCP and CAN FD transmit drivers for CentralNetworkAdapter once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-014, REQ-EE-016, REQ-EE-017 and REQ-EE-020 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669); System 1 production OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwCentralBgAdapterMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::backgroundCarrier
    to vehicleNetworkSoftwareRealization.eeCentralSoftware.eeBackgroundTrafficService {
    item <'MAP-EE-SW-CENTRAL-BG-HAL'> eeSwCentralBgAdapterMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Competing background Ethernet frames handed from
       * EEBackgroundTrafficService across CentralNetworkAdapter in the
       * lower-priority VLAN PCP class (REQ-EE-013, REQ-EE-015).
       */
      attribute :>> semanticSource = "EEBackgroundEthernetFrame taken from external vehicle-domain applications and sent to CentralNetworkAdapter in lower-priority IEEE 802.1Q VLAN PCP class: competing load traffic, no vehicle signal";
      attribute :>> softwareContractArtifact = "CentralNetworkAdapter lower-priority best-effort Ethernet transmit interface and traffic-class configuration, candidate";
      attribute :>> softwareContractMessage = "EEBackgroundEthernetFrame carrying bulk-burst and steady non-safety background flows, candidate";
      attribute :>> softwareContractField = "Ethernet frame payload, lower-priority VLAN PCP class and non-actuation destination address, candidate";
      attribute :>> dataTypeAndUnit = "natural byte counts and IEEE 802.1Q VLAN PCP class index, no vehicle signal unit";
      attribute :>> timingQualityAndState = "concurrent with driving commands on the Ethernet backbone in lower-priority class so background traffic never starves command packets";
      attribute :>> transformationRule = "tags competing frames in lower-priority best-effort class and confines destination away from actuation elements (REQ-EE-013, REQ-EE-015)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target lower-priority Ethernet egress on EEBackgroundTrafficService once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-013 and REQ-EE-015 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669); System 1 production OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwCentralClockMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkSoftwareRealization.eeCentralSoftware.eeCentralClockSyncService {
    item <'MAP-EE-SW-CENTRAL-CLOCK'> eeSwCentralClockMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Central clock-synchronization master transmissions and local clock
       * readback from EECentralClockSyncService (REQ-EE-011, REQ-EE-018).
       */
      attribute :>> semanticSource = "IEEE 802.1AS Ethernet Grandmaster packets, direct CAN FD CanTSyn Time Master frames and local EESwLocalClockReading to EENetworkGatewayService: protocol time-sync metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "CentralNetworkAdapter IEEE 802.1AS high-priority TX, direct CAN FD CanTSyn TX, and local clock-read interface of EECentralClockSyncService, candidate";
      attribute :>> softwareContractMessage = "EEEthernetClockSyncPacket, EECanClockSyncFrame and EESwLocalClockReading, candidate";
      attribute :>> softwareContractField = "sync domain, sequence counter, precise origin timestamp and local synchronized timestamp, candidate";
      attribute :>> dataTypeAndUnit = "timestamps in seconds on the vehicle shared time base (simulation time on the bench), no vehicle signal unit";
      attribute :>> timingQualityAndState = "periodic sync and follow-up transmission in high-priority VLAN PCP class and on direct CAN FD link; anchors all remote node clocks within 5 ms in magnitude of wall-clock time in shaped or direct-route runs without link loss, a 300 ms delay fault or clock-offset injection (REQ-EE-018)";
      attribute :>> transformationRule = "publishes central master time without adding clock offset; supplies synchronized take time to gateway service";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target IEEE 802.1AS and CanTSyn hardware clock-master drivers for EECentralClockSyncService once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-018 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669); System 1 production OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwIdentityReadbackMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::identityRecorder
    to vehicleNetworkSoftwareRealization.eeCentralSoftware.eeNetworkIdentityRecorderService.eeSwRecReadyOut {
    item <'MAP-EE-SW-IDENTITY-READBACK'> eeSwIdentityReadbackMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Pre-run startup identity collection across all three remote compute
       * nodes, record flushing and readiness gating by
       * EENetworkIdentityRecorderService (REQ-EE-023).
       */
      attribute :>> semanticSource = "startup identity reports collected across CentralNetworkAdapter from all three remote compute nodes, timed network identity record file and EESwIdentityReady local gate: configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EENetworkIdentityRecorderService readback collector, run identity file writer and local readiness gate to EENetworkGatewayService, candidate";
      attribute :>> softwareContractMessage = "EENodeIdentityPacket (backbone), EENodeIdentityFrame (direct link), timed network identity record file and EESwIdentityReady, candidate";
      attribute :>> softwareContractField = "route, topology, build commit, source diff digest, configuration file SHA-256 digests including shaping and clock configs, external runtime settings and ready latch, exact";
      attribute :>> dataTypeAndUnit = "strings, hexadecimal SHA-256 digests and one boolean readiness event; no vehicle signal unit";
      attribute :>> timingQualityAndState = "once per run at startup, completing before EENetworkGatewayService takes the first driving command";
      attribute :>> transformationRule = "merges central, actuation zone controller, non-actuation zone controller and actuation ECU identity records unchanged and releases EESwIdentityReady once flushed";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target startup identity recorder paths on EENetworkIdentityRecorderService once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-023 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669); System 1 production OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwActZoneGatewayAdapterMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::commandCarrier
    to vehicleNetworkSoftwareRealization.eeActuationZoneSoftware.zoneCommandGateway.eeSwActZoneGatewayFrameOut {
    item <'MAP-EE-SW-ACT-ZONE-GATEWAY-HAL'> eeSwActZoneGatewayAdapterMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * ZoneCommandGateway unpacks each command packet onto
       * the zone CAN FD bus unchanged across ActuationZoneNetworkAdapter
       * and emits startup identity packets (REQ-EE-014, REQ-EE-020,
       * REQ-EE-023).
       */
      attribute :>> semanticSource = "EECommandFrame unpacked unchanged across ActuationZoneNetworkAdapter carrying DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; detection parts and startup identity packets are protocol or configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "ActuationZoneNetworkAdapter Ethernet RX/TX and zone CAN FD TX/RX interface and zone routing configuration, candidate";
      attribute :>> softwareContractMessage = "EECommandFrame (downlink command) and high-priority VLAN PCP EENodeIdentityPacket (startup readback covering actuation zone gateway, co-located time service and, on the zone route, actuation ECU), candidate";
      attribute :>> softwareContractField = "unpacked 24-byte EECommandFrame unchanged; eeCarriedIdentityFrame covering node gateway, clock-sync and zone-route actuation ECU identity at startup, exact";
      attribute :>> dataTypeAndUnit = "CAN FD payload bytes as built by the central computer; startup metadata carries no vehicle signal unit";
      attribute :>> timingQualityAndState = "one frame sent per received command packet with no command clock read; startup identity sent once before the first command";
      attribute :>> transformationRule = "strips only IEEE 1722 and VLAN PCP headers and repacks no command field or CRC-32 (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 MCU RTOS and zone-gateway drivers for ZoneCommandGateway once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-014, REQ-EE-016, REQ-EE-020 and REQ-EE-023 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669); System 1 production MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwActZoneClockMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkSoftwareRealization.eeActuationZoneSoftware.ethernetToCanTimeGateway {
    item <'MAP-EE-SW-ACT-ZONE-CLOCK'> eeSwActZoneClockMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * IEEE 802.1AS follower and zone CAN FD CanTSyn Time Master contract on
       * EthernetToCanTimeSynchronizationGateway (REQ-EE-011, REQ-EE-018).
       */
      attribute :>> semanticSource = "IEEE 802.1AS packets received from the Ethernet backbone and CanTSyn Sync/Follow-Up frames sent onto the actuation zone CAN FD bus across ActuationZoneNetworkAdapter: protocol time-sync metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "ActuationZoneNetworkAdapter IEEE 802.1AS RX and zone CAN FD CanTSyn TX interface and clock-sync configuration, candidate";
      attribute :>> softwareContractMessage = "EEEthernetClockSyncPacket (inbound) and EECanClockSyncFrame (outbound), candidate";
      attribute :>> softwareContractField = "gPTP sync timestamp and CanTSyn Sync/Follow-Up sequence counter and time base, candidate";
      attribute :>> dataTypeAndUnit = "timestamps in seconds on the vehicle shared time base (simulation time on the bench), no vehicle signal unit";
      attribute :>> timingQualityAndState = "holds actuation zone controller local clock offset within 5 ms in magnitude of wall-clock time in shaped or direct-route runs without link loss, a 300 ms delay fault or clock-offset injection (REQ-EE-018) and transmits periodic CanTSyn frames to the actuation ECU";
      attribute :>> transformationRule = "disciplines local node clock from IEEE 802.1AS without clock-offset injection and translates disciplined time into zone CanTSyn frames";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 MCU RTOS clock support for EthernetToCanTimeSynchronizationGateway once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-018 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669); System 1 production MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwNonActuationZoneBgAdapterMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::backgroundCarrier
    to vehicleNetworkSoftwareRealization.eeNonActuationZoneSoftware.nonActuationTrafficForwarder.eeSwNonActuationZoneClientBgOut {
    item <'MAP-EE-SW-OTHER-ZONE-BG-HAL'> eeSwNonActuationZoneBgAdapterMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Competing background Ethernet egress to the non-actuation sink and
       * pre-run startup identity emission on
       * NonActuationTrafficForwarder (REQ-EE-013, REQ-EE-015,
       * REQ-EE-023).
       */
      attribute :>> semanticSource = "lower-priority EEBackgroundEthernetFrame handed to the non-actuation sink and high-priority EENodeIdentityPacket sent at startup across NonActuationZoneNetworkAdapter: non-safety load and configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "NonActuationZoneNetworkAdapter Ethernet background RX/TX and startup identity TX interface, candidate";
      attribute :>> softwareContractMessage = "EEBackgroundEthernetFrame (to non-actuation sink) and EENodeIdentityPacket (startup readback covering non-actuation zone background and co-located time service), candidate";
      attribute :>> softwareContractField = "background Ethernet payload bytes and startup eeCarriedIdentityFrame covering node background and clock-sync identity, candidate";
      attribute :>> dataTypeAndUnit = "natural byte counts and hexadecimal SHA-256 digests, no vehicle signal unit";
      attribute :>> timingQualityAndState = "hands received background Ethernet frames to the non-actuation sink supporting at least 80% of offered background bytes in every run without Ethernet backbone link loss (REQ-EE-015), without entering actuation paths; sends startup identity once before the first command";
      attribute :>> transformationRule = "passes competing background Ethernet frames solely to the non-actuation sink and exposes zero CAN FD or driving-command path (REQ-EE-013)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 MCU RTOS background-sink drivers for NonActuationTrafficForwarder once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-013, REQ-EE-015 and REQ-EE-023 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669); System 1 production MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwNonActuationZoneClockMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkSoftwareRealization.eeNonActuationZoneSoftware.ethernetTimeClient.eeSwNonActuationZoneClientClockIn {
    item <'MAP-EE-SW-OTHER-ZONE-CLOCK'> eeSwNonActuationZoneClockMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * IEEE 802.1AS follower contract on EthernetTimeSynchronizationClient
       * across NonActuationZoneNetworkAdapter (REQ-EE-011, REQ-EE-018).
       */
      attribute :>> semanticSource = "IEEE 802.1AS packets received from the Ethernet backbone across NonActuationZoneNetworkAdapter: protocol time-sync metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "NonActuationZoneNetworkAdapter IEEE 802.1AS RX interface and clock-sync configuration, candidate";
      attribute :>> softwareContractMessage = "EEEthernetClockSyncPacket (inbound), candidate";
      attribute :>> softwareContractField = "gPTP domain, sequence counter and precise origin timestamp, candidate";
      attribute :>> dataTypeAndUnit = "timestamps in seconds on the vehicle shared time base (simulation time on the bench), no vehicle signal unit";
      attribute :>> timingQualityAndState = "holds non-actuation zone controller local clock offset within 5 ms in magnitude of wall-clock time in shaped or direct-route runs without link loss, a 300 ms delay fault or clock-offset injection (REQ-EE-018)";
      attribute :>> transformationRule = "disciplines local node clock from IEEE 802.1AS without clock-offset injection";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 MCU RTOS gPTP follower drivers for EthernetTimeSynchronizationClient once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-018 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669); System 1 production MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwActuationInputAdapterMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::actuationEnd
    to vehicleNetworkSoftwareRealization.eeActuationSoftware.actuationCommandSupervisor {
    item <'MAP-EE-SW-ACTUATION-INPUT-HAL'> eeSwActuationInputAdapterMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Incoming CAN FD command frames, local synchronized clock check,
       * monotonic elapsed-time absence tracking and startup identity emission
       * on ActuationCommandSupervisor (REQ-EE-019 to REQ-EE-023).
       */
      attribute :>> semanticSource = "EECommandFrame arriving across ActuationNetworkAdapter with DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; detection parts, EESwLocalClockReading, monotonic timer and startup EENodeIdentityFrame are protocol or configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "ActuationNetworkAdapter for both CAN FD channels, CanTimeSynchronizationClient for synchronized time and the independent platform absence timer, candidate";
      attribute :>> softwareContractMessage = "EECommandFrame (inbound), EESwLocalClockReading (local) and EENodeIdentityFrame (startup outbound covering actuation control and co-located CanTSyn time service), candidate";
      attribute :>> softwareContractField = "steeringAngle, acceleration, issueTime, sequenceCount, checkValue, synchronized arrival timestamp, monotonic elapsed time and node startup identity covering control and CanTSyn software, exact";
      attribute :>> dataTypeAndUnit = "steeringAngle in degrees; acceleration in m/s²; issueTime and arrival time in seconds on node clock; elapsed absence in monotonic seconds; sequenceCount uint32; checkValue CRC-32";
      attribute :>> timingQualityAndState = "checks command age across [-5 ms, +100 ms] against local synchronized clock; latches stop response once monotonic absence exceeds 200 ms (onset <= 300 ms)";
      attribute :>> transformationRule = "checks received CRC-32 over the other received parts without computing any detection part anew (REQ-EE-020), checks sequenceCount == referenceCount + 1 and age in [-5 ms, +100 ms], discards invalid frames and keeps monotonic absence independent of clock-offset steps";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 MCU RTOS validation and monotonic absence timer services for ActuationCommandSupervisor once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-019 to REQ-EE-023 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669); System 1 production MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwActuationOutputAdapterMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::actuationEnd
    to vehicleNetworkSoftwareRealization.eeActuationSoftware.actuationCommandSupervisor.eeSwActControlAppliedOut {
    item <'MAP-EE-SW-ACTUATION-OUTPUT-HAL'> eeSwActuationOutputAdapterMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Applied motion set-points handed from ActuationCommandSupervisor
       * across ActuatorOutputAdapter to smart low-level vehicle actuators
       * (REQ-EE-019, REQ-EE-021, REQ-EE-022).
       */
      attribute :>> semanticSource = "applied motion set-points typed by EESwActuatorMotionSetpoint with DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration (or 4 m/s² stop response)";
      attribute :>> softwareContractArtifact = "ActuatorOutputAdapter actuator motion set-point interface consumed by smart low-level steering, drive and brake actuators, candidate";
      attribute :>> softwareContractMessage = "EESwActuatorMotionSetpoint, one update per valid command or latched stop response, candidate";
      attribute :>> softwareContractField = "eeSwSteeringAngleSignal, eeSwAccelerationSignal (alongside inherited steeringAngle and acceleration), exact";
      attribute :>> dataTypeAndUnit = "eeSwSteeringAngleSignal in degrees (positive left); eeSwAccelerationSignal in m/s² (negative decelerate)";
      attribute :>> timingQualityAndState = "updated immediately upon valid command arrival while absence <= 200 ms; nothing before first valid command; latched stop response (4 m/s² deceleration, held steering or 0°) from > 200 ms and <= 300 ms until run end";
      attribute :>> transformationRule = "direct motion set-point hand-off with no upstream vehicle speed input";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target actuator interfaces for ActuatorOutputAdapter once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-019, REQ-EE-021 and REQ-EE-022 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669); System 1 production MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwActuationClockMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkSoftwareRealization.eeActuationNetworkSoftware.canTimeClient.eeSwActClockReadingOut {
    item <'MAP-EE-SW-ACTUATION-CLOCK'> eeSwActuationClockMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * CanTSyn follower and local synchronized clock supply on
       * CanTimeSynchronizationClient (REQ-EE-018, REQ-EE-019).
       */
      attribute :>> semanticSource = "CanTSyn Sync/Follow-Up frames received across ActuationNetworkAdapter and local EESwLocalClockReading handed to ActuationCommandSupervisor: protocol time-sync metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "ActuationNetworkAdapter for CanTSyn RX and CanTimeSynchronizationClient for synchronized time delivery to ActuationCommandSupervisor, candidate";
      attribute :>> softwareContractMessage = "EECanClockSyncFrame (inbound) and EESwLocalClockReading (local outbound), candidate";
      attribute :>> softwareContractField = "CanTSyn sequence counter, time-master timestamp and local synchronized node clock reading, candidate";
      attribute :>> dataTypeAndUnit = "timestamps in seconds on the vehicle shared time base (simulation time on the bench), no vehicle signal unit";
      attribute :>> timingQualityAndState = "holds actuation ECU local clock offset within 5 ms in magnitude of wall-clock time in shaped or direct-route runs without link loss, a 300 ms delay fault or clock-offset injection (REQ-EE-018); reflects System 2 SC-EE-011 +150 ms or -150 ms clock-offset disturbances without altering monotonic absence timers";
      attribute :>> transformationRule = "disciplines local synchronized clock to active CAN FD CanTSyn Time Master and exposes synchronized readings to ActuationCommandSupervisor";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 MCU RTOS CanTSyn follower drivers for CanTimeSynchronizationClient once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-018 and SC-EE-011 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669); System 1 production MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  item gapEESwRuntimeNotSelected : IncrementGap {
    doc /*
     * The platform roles do not select a distribution, RTOS, board or
     * device driver. The Linux timing bench is not a vehicle target. Bind
     * the target APIs when the platform choices are known.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }


  // Concerns and views of the software realization

  concern eeSoftwareStructureConcern : PhysicalStructureConcern {
    doc /*
     * Which node owns each network function, and where does transport end
     * and actuation begin? Which execution layers are references?
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view eeVehicleNetworkSoftwareStructureView {
    viewpoint eeSwStructureViewpoint : PhysicalStructureDefinitionViewpoint {
      frame eeSoftwareStructureConcern;
    }
    expose vehicleNetworkSoftwareRealization;
    expose vehicleNetworkSoftwareRealization::eeScoreCommandContext;
    expose vehicleNetworkSoftwareRealization::eeBackgroundSourceContext;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwCentralOS;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwCentralSCORE;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkIdentityRecorderService;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkGatewayService;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeBackgroundTrafficService;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralClockSyncService;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneRuntime;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::actuationZoneNetworkAdapter;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::zoneCommandGateway;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::ethernetToCanTimeGateway;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::eeSwNonActuationZoneRuntime;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationZoneNetworkAdapter;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationTrafficForwarder;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::ethernetTimeClient;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::eeSwActRuntime;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::actuationNetworkAdapter;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::canTimeClient;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::applicationRuntime;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::actuationCommandSupervisor;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::actuatorOutputAdapter;
    expose vehicleNetworkSoftwareRealization::eeSmartVehicleActuatorsContext;
    expose vehicleNetworkSoftwareRealization::eeNonActuationSinkContext;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    render asTreeDiagram;
  }

  concern eeSoftwareLogicalMappingConcern : PhysicalLogicalMappingConcern {
    doc /*
     * System architects and verification engineers need all five
     * logical elements allocated to the ten software elements across the four
     * compute nodes. Each software element carries one logical role cleanly.
     * An allocation records structural responsibility only and makes no
     * deployment or runtime claim.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  view eeVehicleNetworkSoftwareLogicalMappingView : MVD::MatrixView {
    viewpoint eeSwLogicalMappingViewpoint : PhysicalLogicalMappingViewpoint {
      frame eeSoftwareLogicalMappingConcern;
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
      expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkIdentityRecorderService;
      expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkGatewayService;
      expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeBackgroundTrafficService;
      expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralClockSyncService;
      expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::zoneCommandGateway;
      expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::ethernetToCanTimeGateway;
      expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationTrafficForwarder;
      expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::ethernetTimeClient;
      expose vehicleNetworkSoftwareRealization::eeActuationSoftware::actuationCommandSupervisor;
      expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::canTimeClient;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_VehicleNetworkPhysicalSoftwareRealization::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  concern eeSoftwareExchangeConcern : PhysicalInternalExchangeConcern {
    doc /*
     * How do the two command routes, startup identity and synchronized
     * time cross the boundary between transport and actuation? How does
     * competing traffic stay off both command paths?
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view eeVehicleNetworkSoftwareExchangeView {
    doc /*
     * The two CAN FD routes meet at the actuation network adapter.
     * The application receives commands and a synchronized clock reading,
     * returns startup identity and sends set-points to the vehicle. Port
     * bindings delegate these exchanges to the responsible components.
     */
    viewpoint eeSwExchangeViewpoint : PhysicalInternalExchangeViewpoint {
      frame eeSoftwareExchangeConcern;
    }
    expose vehicleNetworkSoftwareRealization;
    expose vehicleNetworkSoftwareRealization::eeScoreCommandContext;
    expose vehicleNetworkSoftwareRealization::eeScoreCommandContext::eeSwScoreSourceOut;
    expose vehicleNetworkSoftwareRealization::eeBackgroundSourceContext;
    expose vehicleNetworkSoftwareRealization::eeBackgroundSourceContext::eeSwBgSourceOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwCentralCmdIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwCentralBgIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwCentralBackboneCmdOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwCentralBackboneBgOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwCentralBackboneClkOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwCentralDirectCmdOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwCentralDirectClkOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwCentralBackboneIdIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwCentralDirectIdIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter::eeSwCentralAdapterBackboneCmdTxIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter::eeSwCentralAdapterBackboneCmdTxOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter::eeSwCentralAdapterBackboneBgTxIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter::eeSwCentralAdapterBackboneBgTxOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter::eeSwCentralAdapterBackboneClkTxIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter::eeSwCentralAdapterBackboneClkTxOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter::eeSwCentralAdapterDirectCmdTxIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter::eeSwCentralAdapterDirectCmdTxOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter::eeSwCentralAdapterDirectClkTxIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter::eeSwCentralAdapterDirectClkTxOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter::eeSwCentralAdapterBackboneIdRxIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter::eeSwCentralAdapterBackboneIdRxOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter::eeSwCentralAdapterDirectIdRxIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter::eeSwCentralAdapterDirectIdRxOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkIdentityRecorderService;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkIdentityRecorderService::eeSwRecBackboneIdIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkIdentityRecorderService::eeSwRecDirectIdIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkIdentityRecorderService::eeSwRecReadyOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkGatewayService;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkGatewayService::eeSwGwReadyIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkGatewayService::eeSwGwScoreCmdIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkGatewayService::eeSwGwLocalClockIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkGatewayService::eeSwGwBackboneCmdOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkGatewayService::eeSwGwDirectCmdOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeBackgroundTrafficService;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeBackgroundTrafficService::eeSwBgBoundaryIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeBackgroundTrafficService::eeSwBgBackboneOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralClockSyncService;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralClockSyncService::eeSwCentralClkBackboneOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralClockSyncService::eeSwCentralClkDirectOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralClockSyncService::eeSwCentralClkLocalOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwIdentityReadyGate;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwCentralLocalClockToGateway;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwGwToBackboneAdapter;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwGwToDirectAdapter;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwBgToBackboneAdapter;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwClkToBackboneAdapter;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwClkToDirectAdapter;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwBackboneIdFromAdapter;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwDirectIdFromAdapter;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBackboneCmdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBusCmdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBackboneClkIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBusClkOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBusIdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBackboneIdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::actuationZoneNetworkAdapter;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::actuationZoneNetworkAdapter::eeSwActZoneAdapterBackboneCmdRxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::actuationZoneNetworkAdapter::eeSwActZoneAdapterBackboneCmdRxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::actuationZoneNetworkAdapter::eeSwActZoneAdapterBusCmdTxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::actuationZoneNetworkAdapter::eeSwActZoneAdapterBusCmdTxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::actuationZoneNetworkAdapter::eeSwActZoneAdapterBackboneClkRxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::actuationZoneNetworkAdapter::eeSwActZoneAdapterBackboneClkRxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::actuationZoneNetworkAdapter::eeSwActZoneAdapterBusClkTxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::actuationZoneNetworkAdapter::eeSwActZoneAdapterBusClkTxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::actuationZoneNetworkAdapter::eeSwActZoneAdapterBusIdRxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::actuationZoneNetworkAdapter::eeSwActZoneAdapterBusIdRxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::actuationZoneNetworkAdapter::eeSwActZoneAdapterBackboneIdTxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::actuationZoneNetworkAdapter::eeSwActZoneAdapterBackboneIdTxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::zoneCommandGateway;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::zoneCommandGateway::eeSwActZoneGatewayCmdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::zoneCommandGateway::eeSwActZoneGatewayFrameOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::zoneCommandGateway::eeSwActZoneGatewayBusIdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::zoneCommandGateway::eeSwActZoneGatewayBackboneIdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::ethernetToCanTimeGateway;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::ethernetToCanTimeGateway::eeSwActZoneGatewayClkIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::ethernetToCanTimeGateway::eeSwActZoneGatewayCanClkOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneCmdFromAdapter;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneFrameToAdapter;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneClkFromAdapter;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneCanClkToAdapter;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBusIdFromAdapter;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBackboneIdToAdapter;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::eeSwNonActuationZoneBackboneBgIn;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::eeSwNonActuationZoneSinkBgOut;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::eeSwNonActuationZoneBackboneClkIn;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::eeSwNonActuationZoneBackboneIdOut;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationZoneNetworkAdapter;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationZoneNetworkAdapter::eeSwNonActuationZoneAdapterBackboneBgRxIn;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationZoneNetworkAdapter::eeSwNonActuationZoneAdapterBackboneBgRxOut;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationZoneNetworkAdapter::eeSwNonActuationZoneAdapterSinkBgTxIn;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationZoneNetworkAdapter::eeSwNonActuationZoneAdapterSinkBgTxOut;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationZoneNetworkAdapter::eeSwNonActuationZoneAdapterBackboneClkRxIn;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationZoneNetworkAdapter::eeSwNonActuationZoneAdapterBackboneClkRxOut;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationZoneNetworkAdapter::eeSwNonActuationZoneAdapterBackboneIdTxIn;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationZoneNetworkAdapter::eeSwNonActuationZoneAdapterBackboneIdTxOut;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationTrafficForwarder;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationTrafficForwarder::eeSwNonActuationZoneClientBgIn;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationTrafficForwarder::eeSwNonActuationZoneClientBgOut;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationTrafficForwarder::eeSwNonActuationZoneClientBackboneIdOut;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::ethernetTimeClient;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::ethernetTimeClient::eeSwNonActuationZoneClientClockIn;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::eeSwNonActuationZoneBgFromAdapter;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::eeSwNonActuationZoneBgToAdapter;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::eeSwNonActuationZoneClkFromAdapter;
    expose vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::eeSwNonActuationZoneIdToAdapter;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::eeSwActZoneCmdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::eeSwActDirectCmdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::eeSwActZoneClkIn;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::eeSwActDirectClkIn;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::eeSwActZoneIdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::eeSwActDirectIdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::eeSwActZoneCmdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::eeSwActDirectCmdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::eeSwActLocalClockOut;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::eeSwActZoneIdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::eeSwActDirectIdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::actuationNetworkAdapter;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::actuationNetworkAdapter::eeSwActAdapterZoneCmdRxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::actuationNetworkAdapter::eeSwActAdapterZoneCmdRxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::actuationNetworkAdapter::eeSwActAdapterDirectCmdRxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::actuationNetworkAdapter::eeSwActAdapterDirectCmdRxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::actuationNetworkAdapter::eeSwActAdapterZoneClkRxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::actuationNetworkAdapter::eeSwActAdapterZoneClkRxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::actuationNetworkAdapter::eeSwActAdapterDirectClkRxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::actuationNetworkAdapter::eeSwActAdapterDirectClkRxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::actuationNetworkAdapter::eeSwActAdapterZoneIdTxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::actuationNetworkAdapter::eeSwActAdapterZoneIdTxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::actuationNetworkAdapter::eeSwActAdapterDirectIdTxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::actuationNetworkAdapter::eeSwActAdapterDirectIdTxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::canTimeClient;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::canTimeClient::eeSwActClkZoneIn;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::canTimeClient::eeSwActClkDirectIn;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::canTimeClient::eeSwActClockReadingOut;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::eeSwActZoneClkFromAdapter;
    expose vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::eeSwActDirectClkFromAdapter;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActZoneCmdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActDirectCmdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActLocalClockIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActZoneIdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActDirectIdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActSetpointOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::actuationCommandSupervisor;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::actuationCommandSupervisor::eeSwActControlZoneCmdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::actuationCommandSupervisor::eeSwActControlDirectCmdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::actuationCommandSupervisor::eeSwActControlLocalClockIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::actuationCommandSupervisor::eeSwActControlZoneIdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::actuationCommandSupervisor::eeSwActControlDirectIdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::actuationCommandSupervisor::eeSwActControlAppliedOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::actuatorOutputAdapter;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::actuatorOutputAdapter::eeSwActOutAdapterIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::actuatorOutputAdapter::eeSwActOutAdapterOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActAppliedToOutputAdapter;
    expose vehicleNetworkSoftwareRealization::eeSwActZoneCmdToControl;
    expose vehicleNetworkSoftwareRealization::eeSwActDirectCmdToControl;
    expose vehicleNetworkSoftwareRealization::eeSwActLocalClockToControl;
    expose vehicleNetworkSoftwareRealization::eeSwActZoneIdToNetwork;
    expose vehicleNetworkSoftwareRealization::eeSwActDirectIdToNetwork;
    expose vehicleNetworkSoftwareRealization::eeSmartVehicleActuatorsContext;
    expose vehicleNetworkSoftwareRealization::eeSmartVehicleActuatorsContext::eeSwActuatorTargetIn;
    expose vehicleNetworkSoftwareRealization::eeNonActuationSinkContext;
    expose vehicleNetworkSoftwareRealization::eeNonActuationSinkContext::eeSwNonActuationSinkIn;
    expose vehicleNetworkSoftwareRealization::eeSwScoreEventToCentral;
    expose vehicleNetworkSoftwareRealization::eeSwCompetingBgToCentral;
    expose vehicleNetworkSoftwareRealization::eeSwBackboneCmdExchange;
    expose vehicleNetworkSoftwareRealization::eeSwZoneBusCmdExchange;
    expose vehicleNetworkSoftwareRealization::eeSwDirectLinkCmdExchange;
    expose vehicleNetworkSoftwareRealization::eeSwBackboneBgExchange;
    expose vehicleNetworkSoftwareRealization::eeSwBgToNonActuationSink;
    expose vehicleNetworkSoftwareRealization::eeSwBackboneClkToActZone;
    expose vehicleNetworkSoftwareRealization::eeSwBackboneClkToNonActuationZone;
    expose vehicleNetworkSoftwareRealization::eeSwZoneBusClkToActECU;
    expose vehicleNetworkSoftwareRealization::eeSwDirectLinkClkToActECU;
    expose vehicleNetworkSoftwareRealization::eeSwZoneBusIdReadback;
    expose vehicleNetworkSoftwareRealization::eeSwBackboneActZoneIdReadback;
    expose vehicleNetworkSoftwareRealization::eeSwBackboneNonActuationZoneIdReadback;
    expose vehicleNetworkSoftwareRealization::eeSwDirectLinkIdReadback;
    expose vehicleNetworkSoftwareRealization::eeSwActuatorSetpointToVehicle;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::InterfaceUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    render asInterconnectionDiagram;
  }
}
