/*
 * Living 150% E/E vehicle-network physical software realization (SAF Physical
 * Domain, ADR 0030): four node software stacks, five local HALs, ten software
 * elements, and SoftwareToNodeAssignment allocations.
 *
 * Refactor-equivalence provenance (ADR 0029): consolidated by inspection from
 * INC-EE-001 (BL-EE-001-P11, commit 95d63671) and INC-EE-002 (BL-EE-002-P11,
 * commit eb23f669) anchored at tag baseline/pre-mbple-consolidation-2026-12
 * (commit 1ff71fdc) and configuration-management/baselines/bl-ee-001-p11.md
 * and bl-ee-002-p11.md. Retained verdicts stay bound to their executed
 * pre-refactor commits; no fresh runtime execution is claimed here.
 */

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

  /* ─── Software-contract items and ports added by this package ─── */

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
     * Applied motion set-points crossing EEActuationOutputHAL to smart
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
     * Applied motion set-points leaving EEActuationControlFirmware or
     * EEActuationOutputHAL toward smart low-level vehicle actuators.
     */
    out item eeSwActuatorSetpoint : EESwActuatorMotionSetpoint;
  }

  port def EESwActuatorSetpointIn {
    doc /*
     * Applied motion set-points entering EEActuationOutputHAL or smart
     * low-level vehicle actuators.
     */
    in item eeSwActuatorSetpoint : EESwActuatorMotionSetpoint;
  }

  /* ─── Execution runtime and local node-level HAL layers (no allocation) ─── */

  part def EEEmbeddedRuntimeLayer :> ExecutionRuntime {
    doc /*
     * Abstract microcontroller embedded runtime and basic software layer for
     * both zone controllers and the actuation ECU. It covers task scheduling,
     * timer services and interrupt handling without selecting a concrete RTOS
     * or target hardware board (gapEESwRuntimeNotSelected). Carries no
     * logical element and receives no logical allocation.
     */
  }

  part def EECentralNetworkHAL {
    doc /*
     * Local node-level network and clock HAL on the central computer's network
     * side. It isolates central vehicle-network services from IEEE 1722
     * Ethernet drivers, IEEE 802.1Q VLAN PCP egress queuing, IEEE 802.1AS
     * timestamping and direct CAN FD drivers. It carries command, background,
     * clock-sync and startup identity items unchanged and computes no
     * detection part (REQ-EE-020). Carries no logical element and receives no
     * logical allocation.
     */
    port eeSwCentralHalBackboneCmdTxIn : EECommandPacketIn;
    port eeSwCentralHalBackboneCmdTxOut : EECommandPacketOut;
    port eeSwCentralHalBackboneBgTxIn : EEBackgroundFrameIn;
    port eeSwCentralHalBackboneBgTxOut : EEBackgroundFrameOut;
    port eeSwCentralHalBackboneClkTxIn : EEEthernetClockSyncIn;
    port eeSwCentralHalBackboneClkTxOut : EEEthernetClockSyncOut;
    port eeSwCentralHalDirectCmdTxIn : EECommandFrameIn;
    port eeSwCentralHalDirectCmdTxOut : EECommandFrameOut;
    port eeSwCentralHalDirectClkTxIn : EECanClockSyncIn;
    port eeSwCentralHalDirectClkTxOut : EECanClockSyncOut;
    port eeSwCentralHalBackboneIdRxIn : EENodeIdentityPacketIn;
    port eeSwCentralHalBackboneIdRxOut : EENodeIdentityPacketOut;
    port eeSwCentralHalDirectIdRxIn : EENodeIdentityFrameIn;
    port eeSwCentralHalDirectIdRxOut : EENodeIdentityFrameOut;
  }

  part def EEActuationZoneNetworkHAL {
    doc /*
     * Local node-level network and clock HAL on the actuation zone controller.
     * It abstracts Ethernet IEEE 1722, IEEE 802.1Q VLAN PCP and IEEE 802.1AS
     * drivers plus zone CAN FD and CanTSyn drivers. It exposes zero competing
     * background traffic port (REQ-EE-013), carries items unchanged and
     * computes no detection part (REQ-EE-020). Carries no logical element and
     * receives no logical allocation.
     */
    port eeSwActZoneHalBackboneCmdRxIn : EECommandPacketIn;
    port eeSwActZoneHalBackboneCmdRxOut : EECommandPacketOut;
    port eeSwActZoneHalBusCmdTxIn : EECommandFrameIn;
    port eeSwActZoneHalBusCmdTxOut : EECommandFrameOut;
    port eeSwActZoneHalBackboneClkRxIn : EEEthernetClockSyncIn;
    port eeSwActZoneHalBackboneClkRxOut : EEEthernetClockSyncOut;
    port eeSwActZoneHalBusClkTxIn : EECanClockSyncIn;
    port eeSwActZoneHalBusClkTxOut : EECanClockSyncOut;
    port eeSwActZoneHalBusIdRxIn : EENodeIdentityFrameIn;
    port eeSwActZoneHalBusIdRxOut : EENodeIdentityFrameOut;
    port eeSwActZoneHalBackboneIdTxIn : EENodeIdentityPacketIn;
    port eeSwActZoneHalBackboneIdTxOut : EENodeIdentityPacketOut;
  }

  part def EEOtherZoneNetworkHAL {
    doc /*
     * Local node-level network and clock HAL on the other zone controller. It
     * abstracts lower-priority competing background Ethernet ingress and
     * non-actuation sink egress, IEEE 802.1AS ingress and high-priority
     * startup identity egress. It exposes zero driving-command port and zero
     * CAN FD item port (REQ-EE-013). Carries no logical element and receives
     * no logical allocation.
     */
    port eeSwOtherZoneHalBackboneBgRxIn : EEBackgroundFrameIn;
    port eeSwOtherZoneHalBackboneBgRxOut : EEBackgroundFrameOut;
    port eeSwOtherZoneHalSinkBgTxIn : EEBackgroundFrameIn;
    port eeSwOtherZoneHalSinkBgTxOut : EEBackgroundFrameOut;
    port eeSwOtherZoneHalBackboneClkRxIn : EEEthernetClockSyncIn;
    port eeSwOtherZoneHalBackboneClkRxOut : EEEthernetClockSyncOut;
    port eeSwOtherZoneHalBackboneIdTxIn : EENodeIdentityPacketIn;
    port eeSwOtherZoneHalBackboneIdTxOut : EENodeIdentityPacketOut;
  }

  part def EEActuationNetworkHAL {
    doc /*
     * Local node-level dual-channel CAN FD and clock HAL on the actuation ECU.
     * It abstracts zone-bus and direct-link CAN FD drivers, CanTSyn receive
     * access and monotonic elapsed local time readback independent of
     * synchronized clock steps (REQ-EE-022). It exposes zero competing
     * background traffic port (REQ-EE-013) and computes no detection part
     * (REQ-EE-020). Carries no logical element and receives no logical
     * allocation.
     */
    port eeSwActHalZoneCmdRxIn : EECommandFrameIn;
    port eeSwActHalZoneCmdRxOut : EECommandFrameOut;
    port eeSwActHalDirectCmdRxIn : EECommandFrameIn;
    port eeSwActHalDirectCmdRxOut : EECommandFrameOut;
    port eeSwActHalZoneClkRxIn : EECanClockSyncIn;
    port eeSwActHalZoneClkRxOut : EECanClockSyncOut;
    port eeSwActHalDirectClkRxIn : EECanClockSyncIn;
    port eeSwActHalDirectClkRxOut : EECanClockSyncOut;
    port eeSwActHalZoneIdTxIn : EENodeIdentityFrameIn;
    port eeSwActHalZoneIdTxOut : EENodeIdentityFrameOut;
    port eeSwActHalDirectIdTxIn : EENodeIdentityFrameIn;
    port eeSwActHalDirectIdTxOut : EENodeIdentityFrameOut;
  }

  part def EEActuationOutputHAL {
    doc /*
     * Local node-level actuator output HAL on the actuation ECU. It hands
     * applied steering angle and acceleration motion set-points from
     * EEActuationControlFirmware to smart low-level vehicle actuators. It
     * needs no upstream vehicle speed input. Carries no logical element and
     * receives no logical allocation.
     */
    port eeSwActOutHalIn : EESwActuatorSetpointIn;
    port eeSwActOutHalOut : EESwActuatorSetpointOut;
  }

  /* ─── The ten single-responsibility software elements ─── */

  part def EENetworkIdentityRecorderService {
    doc /*
     * Carries identityRecorder on the central computer as a standalone
     * Eclipse S-CORE service on the main-side OS (REQ-EE-023). It starts
     * before EENetworkGatewayService takes any driving command. It
     * collects pre-run startup identity reports from all three remote compute
     * nodes through EECentralNetworkHAL. It combines them with central
     * build commit, source diff, shaping, clock and route configuration
     * SHA-256 digests and external runtime settings. It writes the timed
     * network identity record file as a System 1 self-report that System 2
     * only reads. Once flushed, it releases EESwIdentityReady to
     * EENetworkGatewayService. Assigned to eeCentralComputer via
     * SoftwareToNodeAssignment. On the bench, a testbed process stands in for
     * it.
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
     * REQ-EE-017). Assigned to eeCentralComputer via
     * SoftwareToNodeAssignment. On the bench, a testbed process stands in for
     * it.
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
     * it to EECentralNetworkHAL for the Ethernet backbone. It connects to
     * neither driving-command carriage nor clock synchronization. Assigned to
     * eeCentralComputer via SoftwareToNodeAssignment. On the bench, a
     * testbed process stands in for it.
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
     * CAN FD link through EECentralNetworkHAL. It also supplies local
     * synchronized EESwLocalClockReading values to
     * EENetworkGatewayService. Assigned to eeCentralComputer via
     * SoftwareToNodeAssignment. On the bench, a testbed process stands in for
     * it.
     */
    port eeSwCentralClkBackboneOut : EEEthernetClockSyncOut;
    port eeSwCentralClkDirectOut : EECanClockSyncOut;
    port eeSwCentralClkLocalOut : EESwLocalClockReadingOut;
  }

  part def EEActuationZoneGatewayFirmware {
    doc /*
     * Carries commandCarrier on the actuation zone controller above
     * EEEmbeddedRuntimeLayer and EEActuationZoneNetworkHAL. It takes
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
     * eeActuationZoneController via SoftwareToNodeAssignment. On the
     * bench, a testbed process stands in for it.
     */
    port eeSwActZoneFwCmdIn : EECommandPacketIn;
    port eeSwActZoneFwFrameOut : EECommandFrameOut;
    port eeSwActZoneFwBusIdIn : EENodeIdentityFrameIn;
    port eeSwActZoneFwBackboneIdOut : EENodeIdentityPacketOut;
  }

  part def EEActuationZoneClockSyncFirmware {
    doc /*
     * Carries clockSynchronizer on the actuation zone controller above
     * EEEmbeddedRuntimeLayer and EEActuationZoneNetworkHAL
     * (REQ-EE-011, REQ-EE-018). In shaped or direct-route runs without link
     * loss, a 300 ms delay fault or clock-offset injection, it follows
     * IEEE 802.1AS from the Ethernet backbone. That holds local clock offset
     * within 5 ms in magnitude of wall-clock time. It acts as zone CAN FD
     * CanTSyn Time Master, sending EECanClockSyncFrame messages across
     * EEActuationZoneNetworkHAL to the actuation ECU. Its build and
     * IEEE 802.1AS and CanTSyn configuration identity reports through the
     * co-located gateway firmware at startup (REQ-EE-023). Assigned to
     * eeActuationZoneController via SoftwareToNodeAssignment. On the
     * bench, a testbed process stands in for it.
     */
    port eeSwActZoneFwClkIn : EEEthernetClockSyncIn;
    port eeSwActZoneFwCanClkOut : EECanClockSyncOut;
  }

  part def EEOtherZoneBackgroundFirmware {
    doc /*
     * Carries backgroundCarrier on the other zone controller above
     * EEEmbeddedRuntimeLayer and EEOtherZoneNetworkHAL (REQ-EE-013,
     * REQ-EE-015). It takes lower-priority competing background Ethernet
     * frames from the backbone and hands them across the non-actuation
     * boundary to the non-actuation sink. It receives zero driving commands
     * and exchanges zero items on its CAN FD bus. At startup before the first
     * command, it sends this node's combined high-priority VLAN PCP
     * EENodeIdentityPacket over the Ethernet backbone (REQ-EE-023). That
     * identity covers both background and co-located clock-sync software and
     * configuration. Assigned to eeOtherZoneController via
     * SoftwareToNodeAssignment. On the bench, a testbed process stands in for
     * it.
     */
    port eeSwOtherZoneFwBgIn : EEBackgroundFrameIn;
    port eeSwOtherZoneFwBgOut : EEBackgroundFrameOut;
    port eeSwOtherZoneFwBackboneIdOut : EENodeIdentityPacketOut;
  }

  part def EEOtherZoneClockSyncFirmware {
    doc /*
     * Carries clockSynchronizer on the other zone controller above
     * EEEmbeddedRuntimeLayer and EEOtherZoneNetworkHAL (REQ-EE-011,
     * REQ-EE-018). In shaped or direct-route runs without link loss, a 300 ms
     * delay fault or clock-offset injection, it follows IEEE 802.1AS from the
     * Ethernet backbone. That holds local clock offset within 5 ms in
     * magnitude of wall-clock time. Its build and IEEE 802.1AS configuration
     * identity reports through the co-located background firmware at startup
     * (REQ-EE-023). Assigned to eeOtherZoneController via
     * SoftwareToNodeAssignment. On the bench, a testbed process stands in for
     * it.
     */
    port eeSwOtherZoneFwClockIn : EEEthernetClockSyncIn;
  }

  part def EEActuationControlFirmware {
    doc /*
     * Carries actuationEnd on the actuation ECU above
     * EEEmbeddedRuntimeLayer, EEActuationNetworkHAL and
     * EEActuationOutputHAL. At startup before the first command, it sends
     * this node's combined EENodeIdentityFrame on the active CAN FD route
     * (REQ-EE-023). That identity covers both actuation control and co-located
     * CanTSyn clock-sync software and configuration. For each incoming
     * EECommandFrame, it reads local synchronized time from
     * EEActuationClockSyncFirmware. It checks CRC-32, sequence count and
     * issue-time age across [-5 ms, +100 ms] without computing any detection
     * part anew (REQ-EE-019 to REQ-EE-021). Valid commands update
     * EESwActuatorMotionSetpoint at EEActuationOutputHAL immediately
     * while absence stays within 200 ms. It gives nothing before the first
     * valid command and ignores invalid frames. It tracks valid-command
     * absence on monotonic elapsed local time independent of synchronized
     * clock-offset steps. Once more than 200 ms of simulation time pass with
     * no valid command, it latches the 4 m/s² stop response by 300 ms
     * (REQ-EE-022). Assigned to eeActuationECU via
     * SoftwareToNodeAssignment. On the bench, a testbed process stands in for
     * it.
     */
    port eeSwActFwZoneCmdIn : EECommandFrameIn;
    port eeSwActFwDirectCmdIn : EECommandFrameIn;
    port eeSwActFwLocalClockIn : EESwLocalClockReadingIn;
    port eeSwActFwZoneIdOut : EENodeIdentityFrameOut;
    port eeSwActFwDirectIdOut : EENodeIdentityFrameOut;
    port eeSwActFwAppliedOut : EESwActuatorSetpointOut;
  }

  part def EEActuationClockSyncFirmware {
    doc /*
     * Carries clockSynchronizer on the actuation ECU above
     * EEEmbeddedRuntimeLayer and EEActuationNetworkHAL (REQ-EE-011,
     * REQ-EE-018). It follows CanTSyn Sync and Follow-Up frames on the active
     * CAN FD link. Local clock offset stays within 5 ms in magnitude of
     * wall-clock time. That holds in shaped or direct-route runs without link
     * loss, a 300 ms delay fault or clock-offset injection. It supplies
     * synchronized EESwLocalClockReading values to
     * EEActuationControlFirmware for command age checking, including
     * under System 2 SC-EE-011 clock-offset injection. Its build and CanTSyn
     * configuration identity reports through the co-located actuation control
     * firmware at startup (REQ-EE-023). Assigned to eeActuationECU via
     * SoftwareToNodeAssignment. On the bench, a testbed process stands in for
     * it.
     */
    port eeSwActClkZoneIn : EECanClockSyncIn;
    port eeSwActClkDirectIn : EECanClockSyncIn;
    port eeSwActClockReadingOut : EESwLocalClockReadingOut;
  }

  /* ─── Node software stacks across all four active compute nodes ─── */

  part def EECentralSoftwareStack {
    doc /*
     * Software and execution layers on the central computer's network side
     * (imported compute node eeCentralComputer, never redeclared here).
     * Runs on main-side OSPlatformLayer and EclipseSCORE of
     * DE4SDV_SDVPlatformStack above EECentralNetworkHAL without touching
     * the guest or hypervisor side. Carries no logical element itself; its
     * four services carry the central logical roles.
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
    part eeCentralNetworkHAL : EECentralNetworkHAL;
    part eeNetworkIdentityRecorderService : EENetworkIdentityRecorderService;
    part eeNetworkGatewayService : EENetworkGatewayService;
    part eeBackgroundTrafficService : EEBackgroundTrafficService;
    part eeCentralClockSyncService : EECentralClockSyncService;

    bind eeSwCentralCmdIn = eeNetworkGatewayService.eeSwGwScoreCmdIn;
    bind eeSwCentralBgIn = eeBackgroundTrafficService.eeSwBgBoundaryIn;
    bind eeSwCentralBackboneCmdOut = eeCentralNetworkHAL.eeSwCentralHalBackboneCmdTxOut;
    bind eeSwCentralBackboneBgOut = eeCentralNetworkHAL.eeSwCentralHalBackboneBgTxOut;
    bind eeSwCentralBackboneClkOut = eeCentralNetworkHAL.eeSwCentralHalBackboneClkTxOut;
    bind eeSwCentralDirectCmdOut = eeCentralNetworkHAL.eeSwCentralHalDirectCmdTxOut;
    bind eeSwCentralDirectClkOut = eeCentralNetworkHAL.eeSwCentralHalDirectClkTxOut;
    bind eeSwCentralBackboneIdIn = eeCentralNetworkHAL.eeSwCentralHalBackboneIdRxIn;
    bind eeSwCentralDirectIdIn = eeCentralNetworkHAL.eeSwCentralHalDirectIdRxIn;

    connection eeSwIdentityReadyGate
      connect eeNetworkIdentityRecorderService.eeSwRecReadyOut to eeNetworkGatewayService.eeSwGwReadyIn;
    connection eeSwCentralLocalClockToGateway
      connect eeCentralClockSyncService.eeSwCentralClkLocalOut to eeNetworkGatewayService.eeSwGwLocalClockIn;
    connection eeSwGwToBackboneHAL
      connect eeNetworkGatewayService.eeSwGwBackboneCmdOut to eeCentralNetworkHAL.eeSwCentralHalBackboneCmdTxIn;
    connection eeSwGwToDirectHAL
      connect eeNetworkGatewayService.eeSwGwDirectCmdOut to eeCentralNetworkHAL.eeSwCentralHalDirectCmdTxIn;
    connection eeSwBgToBackboneHAL
      connect eeBackgroundTrafficService.eeSwBgBackboneOut to eeCentralNetworkHAL.eeSwCentralHalBackboneBgTxIn;
    connection eeSwClkToBackboneHAL
      connect eeCentralClockSyncService.eeSwCentralClkBackboneOut to eeCentralNetworkHAL.eeSwCentralHalBackboneClkTxIn;
    connection eeSwClkToDirectHAL
      connect eeCentralClockSyncService.eeSwCentralClkDirectOut to eeCentralNetworkHAL.eeSwCentralHalDirectClkTxIn;
    connection eeSwBackboneIdFromHAL
      connect eeCentralNetworkHAL.eeSwCentralHalBackboneIdRxOut to eeNetworkIdentityRecorderService.eeSwRecBackboneIdIn;
    connection eeSwDirectIdFromHAL
      connect eeCentralNetworkHAL.eeSwCentralHalDirectIdRxOut to eeNetworkIdentityRecorderService.eeSwRecDirectIdIn;
  }

  part def EEActuationZoneSoftwareStack {
    doc /*
     * Software and execution layers on the actuation zone controller (imported
     * compute node eeActuationZoneController, never redeclared here).
     * Runs gateway and clock-sync firmware on EEEmbeddedRuntimeLayer
     * above EEActuationZoneNetworkHAL. Carries no logical element itself.
     */
    port eeSwActZoneBackboneCmdIn : EECommandPacketIn;
    port eeSwActZoneBusCmdOut : EECommandFrameOut;
    port eeSwActZoneBackboneClkIn : EEEthernetClockSyncIn;
    port eeSwActZoneBusClkOut : EECanClockSyncOut;
    port eeSwActZoneBusIdIn : EENodeIdentityFrameIn;
    port eeSwActZoneBackboneIdOut : EENodeIdentityPacketOut;
    part eeSwActZoneRuntime : EEEmbeddedRuntimeLayer;
    part eeActZoneNetworkHAL : EEActuationZoneNetworkHAL;
    part eeActuationZoneGatewayFirmware : EEActuationZoneGatewayFirmware;
    part eeActuationZoneClockSyncFirmware : EEActuationZoneClockSyncFirmware;

    bind eeSwActZoneBackboneCmdIn = eeActZoneNetworkHAL.eeSwActZoneHalBackboneCmdRxIn;
    bind eeSwActZoneBusCmdOut = eeActZoneNetworkHAL.eeSwActZoneHalBusCmdTxOut;
    bind eeSwActZoneBackboneClkIn = eeActZoneNetworkHAL.eeSwActZoneHalBackboneClkRxIn;
    bind eeSwActZoneBusClkOut = eeActZoneNetworkHAL.eeSwActZoneHalBusClkTxOut;
    bind eeSwActZoneBusIdIn = eeActZoneNetworkHAL.eeSwActZoneHalBusIdRxIn;
    bind eeSwActZoneBackboneIdOut = eeActZoneNetworkHAL.eeSwActZoneHalBackboneIdTxOut;

    connection eeSwActZoneCmdFromHAL
      connect eeActZoneNetworkHAL.eeSwActZoneHalBackboneCmdRxOut to eeActuationZoneGatewayFirmware.eeSwActZoneFwCmdIn;
    connection eeSwActZoneFrameToHAL
      connect eeActuationZoneGatewayFirmware.eeSwActZoneFwFrameOut to eeActZoneNetworkHAL.eeSwActZoneHalBusCmdTxIn;
    connection eeSwActZoneClkFromHAL
      connect eeActZoneNetworkHAL.eeSwActZoneHalBackboneClkRxOut to eeActuationZoneClockSyncFirmware.eeSwActZoneFwClkIn;
    connection eeSwActZoneCanClkToHAL
      connect eeActuationZoneClockSyncFirmware.eeSwActZoneFwCanClkOut to eeActZoneNetworkHAL.eeSwActZoneHalBusClkTxIn;
    connection eeSwActZoneBusIdFromHAL
      connect eeActZoneNetworkHAL.eeSwActZoneHalBusIdRxOut to eeActuationZoneGatewayFirmware.eeSwActZoneFwBusIdIn;
    connection eeSwActZoneBackboneIdToHAL
      connect eeActuationZoneGatewayFirmware.eeSwActZoneFwBackboneIdOut to eeActZoneNetworkHAL.eeSwActZoneHalBackboneIdTxIn;
  }

  part def EEOtherZoneSoftwareStack {
    doc /*
     * Software and execution layers on the other zone controller (imported
     * compute node eeOtherZoneController, never redeclared here). Runs
     * background-traffic and clock-sync firmware on
     * EEEmbeddedRuntimeLayer above EEOtherZoneNetworkHAL. Carries
     * no logical element itself.
     */
    port eeSwOtherZoneBackboneBgIn : EEBackgroundFrameIn;
    port eeSwOtherZoneSinkBgOut : EEBackgroundFrameOut;
    port eeSwOtherZoneBackboneClkIn : EEEthernetClockSyncIn;
    port eeSwOtherZoneBackboneIdOut : EENodeIdentityPacketOut;
    part eeSwOtherZoneRuntime : EEEmbeddedRuntimeLayer;
    part eeOtherZoneNetworkHAL : EEOtherZoneNetworkHAL;
    part eeOtherZoneBackgroundFirmware : EEOtherZoneBackgroundFirmware;
    part eeOtherZoneClockSyncFirmware : EEOtherZoneClockSyncFirmware;

    bind eeSwOtherZoneBackboneBgIn = eeOtherZoneNetworkHAL.eeSwOtherZoneHalBackboneBgRxIn;
    bind eeSwOtherZoneSinkBgOut = eeOtherZoneNetworkHAL.eeSwOtherZoneHalSinkBgTxOut;
    bind eeSwOtherZoneBackboneClkIn = eeOtherZoneNetworkHAL.eeSwOtherZoneHalBackboneClkRxIn;
    bind eeSwOtherZoneBackboneIdOut = eeOtherZoneNetworkHAL.eeSwOtherZoneHalBackboneIdTxOut;

    connection eeSwOtherZoneBgFromHAL
      connect eeOtherZoneNetworkHAL.eeSwOtherZoneHalBackboneBgRxOut to eeOtherZoneBackgroundFirmware.eeSwOtherZoneFwBgIn;
    connection eeSwOtherZoneBgToHAL
      connect eeOtherZoneBackgroundFirmware.eeSwOtherZoneFwBgOut to eeOtherZoneNetworkHAL.eeSwOtherZoneHalSinkBgTxIn;
    connection eeSwOtherZoneClkFromHAL
      connect eeOtherZoneNetworkHAL.eeSwOtherZoneHalBackboneClkRxOut to eeOtherZoneClockSyncFirmware.eeSwOtherZoneFwClockIn;
    connection eeSwOtherZoneIdToHAL
      connect eeOtherZoneBackgroundFirmware.eeSwOtherZoneFwBackboneIdOut to eeOtherZoneNetworkHAL.eeSwOtherZoneHalBackboneIdTxIn;
  }

  part def EEActuationSoftwareStack {
    doc /*
     * Software and execution layers on the actuation ECU (imported compute
     * node eeActuationECU, never redeclared here). Runs actuation control
     * and clock-sync firmware on EEEmbeddedRuntimeLayer above
     * EEActuationNetworkHAL and EEActuationOutputHAL. Carries no
     * logical element itself.
     */
    port eeSwActZoneCmdIn : EECommandFrameIn;
    port eeSwActDirectCmdIn : EECommandFrameIn;
    port eeSwActZoneClkIn : EECanClockSyncIn;
    port eeSwActDirectClkIn : EECanClockSyncIn;
    port eeSwActZoneIdOut : EENodeIdentityFrameOut;
    port eeSwActDirectIdOut : EENodeIdentityFrameOut;
    port eeSwActSetpointOut : EESwActuatorSetpointOut;
    part eeSwActRuntime : EEEmbeddedRuntimeLayer;
    part eeActuationNetworkHAL : EEActuationNetworkHAL;
    part eeActuationOutputHAL : EEActuationOutputHAL;
    part eeActuationControlFirmware : EEActuationControlFirmware;
    part eeActuationClockSyncFirmware : EEActuationClockSyncFirmware;

    bind eeSwActZoneCmdIn = eeActuationNetworkHAL.eeSwActHalZoneCmdRxIn;
    bind eeSwActDirectCmdIn = eeActuationNetworkHAL.eeSwActHalDirectCmdRxIn;
    bind eeSwActZoneClkIn = eeActuationNetworkHAL.eeSwActHalZoneClkRxIn;
    bind eeSwActDirectClkIn = eeActuationNetworkHAL.eeSwActHalDirectClkRxIn;
    bind eeSwActZoneIdOut = eeActuationNetworkHAL.eeSwActHalZoneIdTxOut;
    bind eeSwActDirectIdOut = eeActuationNetworkHAL.eeSwActHalDirectIdTxOut;
    bind eeSwActSetpointOut = eeActuationOutputHAL.eeSwActOutHalOut;

    connection eeSwActZoneCmdFromHAL
      connect eeActuationNetworkHAL.eeSwActHalZoneCmdRxOut to eeActuationControlFirmware.eeSwActFwZoneCmdIn;
    connection eeSwActDirectCmdFromHAL
      connect eeActuationNetworkHAL.eeSwActHalDirectCmdRxOut to eeActuationControlFirmware.eeSwActFwDirectCmdIn;
    connection eeSwActZoneClkFromHAL
      connect eeActuationNetworkHAL.eeSwActHalZoneClkRxOut to eeActuationClockSyncFirmware.eeSwActClkZoneIn;
    connection eeSwActDirectClkFromHAL
      connect eeActuationNetworkHAL.eeSwActHalDirectClkRxOut to eeActuationClockSyncFirmware.eeSwActClkDirectIn;
    connection eeSwActLocalClockToControl
      connect eeActuationClockSyncFirmware.eeSwActClockReadingOut to eeActuationControlFirmware.eeSwActFwLocalClockIn;
    connection eeSwActAppliedToOutputHAL
      connect eeActuationControlFirmware.eeSwActFwAppliedOut to eeActuationOutputHAL.eeSwActOutHalIn;
    connection eeSwActZoneIdToHAL
      connect eeActuationControlFirmware.eeSwActFwZoneIdOut to eeActuationNetworkHAL.eeSwActHalZoneIdTxIn;
    connection eeSwActDirectIdToHAL
      connect eeActuationControlFirmware.eeSwActFwDirectIdOut to eeActuationNetworkHAL.eeSwActHalDirectIdTxIn;
  }

  /* ─── Context realizations outside the timed vehicle network boundary ─── */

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
     * set-points from EEActuationOutputHAL and sends zero upstream vehicle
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
     * EEOtherZoneBackgroundFirmware and sends nothing back. Carries no
     * logical element and receives no logical allocation. On the bench, a
     * testbed background sink stands in for it.
     */
    port eeSwNonActuationSinkIn : EEBackgroundFrameIn;
  }

  /* ─── The timed vehicle network physical software system ─── */

  #PhysicalSoftwareRealization part def VehicleNetworkSoftwareRealization :> VehicleNetworkSystem {
    doc /*
     * Physical software realization of the timed zonal vehicle network,
     * specializing VehicleNetworkSystem. It contains four node software
     * stacks covering all four active compute nodes: central computer network
     * side, actuation zone controller, other zone controller and actuation
     * ECU. Each stack holds execution layers, local node-level HALs and
     * software elements, totaling ten software elements. Four System 1
     * external contexts sit outside the boundary: S-CORE command source,
     * background-traffic source, smart low-level actuators and non-actuation
     * sink. The four compute nodes stay declared once in
     * DE4SDV_VehicleNetworkPhysicalEERealization and bind to their software
     * elements via SoftwareToNodeAssignment allocations. No part here stands
     * for an element of the bench.
     */
    ref part eeScoreCommandContext : EEScoreCommandContext;
    ref part eeBackgroundSourceContext : EEBackgroundSourceContext;
    part eeCentralSoftware : EECentralSoftwareStack;
    part eeActuationZoneSoftware : EEActuationZoneSoftwareStack;
    part eeOtherZoneSoftware : EEOtherZoneSoftwareStack;
    part eeActuationSoftware : EEActuationSoftwareStack;
    ref part eeSmartVehicleActuatorsContext : EESmartVehicleActuatorsContext;
    ref part eeNonActuationSinkContext : EENonActuationSinkContext;

    // Boundary ingress from S-CORE path and external competing-load applications.
    connection eeSwScoreEventToCentral
      connect eeScoreCommandContext.eeSwScoreSourceOut to eeCentralSoftware.eeSwCentralCmdIn;
    connection eeSwCompetingBgToCentral
      connect eeBackgroundSourceContext.eeSwBgSourceOut to eeCentralSoftware.eeSwCentralBgIn;

    // Downlink driving-command exchanges across node HALs.
    connection eeSwBackboneCmdExchange
      connect eeCentralSoftware.eeSwCentralBackboneCmdOut to eeActuationZoneSoftware.eeSwActZoneBackboneCmdIn;
    connection eeSwZoneBusCmdExchange
      connect eeActuationZoneSoftware.eeSwActZoneBusCmdOut to eeActuationSoftware.eeSwActZoneCmdIn;
    connection eeSwDirectLinkCmdExchange
      connect eeCentralSoftware.eeSwCentralDirectCmdOut to eeActuationSoftware.eeSwActDirectCmdIn;

    // Isolated competing background Ethernet exchanges across node HALs.
    connection eeSwBackboneBgExchange
      connect eeCentralSoftware.eeSwCentralBackboneBgOut to eeOtherZoneSoftware.eeSwOtherZoneBackboneBgIn;
    connection eeSwBgToNonActuationSink
      connect eeOtherZoneSoftware.eeSwOtherZoneSinkBgOut to eeNonActuationSinkContext.eeSwNonActuationSinkIn;

    // Node clock-synchronization exchanges across all four compute nodes (IEEE 802.1AS and CanTSyn).
    connection eeSwBackboneClkToActZone
      connect eeCentralSoftware.eeSwCentralBackboneClkOut to eeActuationZoneSoftware.eeSwActZoneBackboneClkIn;
    connection eeSwBackboneClkToOtherZone
      connect eeCentralSoftware.eeSwCentralBackboneClkOut to eeOtherZoneSoftware.eeSwOtherZoneBackboneClkIn;
    connection eeSwZoneBusClkToActECU
      connect eeActuationZoneSoftware.eeSwActZoneBusClkOut to eeActuationSoftware.eeSwActZoneClkIn;
    connection eeSwDirectLinkClkToActECU
      connect eeCentralSoftware.eeSwCentralDirectClkOut to eeActuationSoftware.eeSwActDirectClkIn;

    // Startup identity readback across all three remote compute nodes before the first command (REQ-EE-023).
    connection eeSwZoneBusIdReadback
      connect eeActuationSoftware.eeSwActZoneIdOut to eeActuationZoneSoftware.eeSwActZoneBusIdIn;
    connection eeSwBackboneActZoneIdReadback
      connect eeActuationZoneSoftware.eeSwActZoneBackboneIdOut to eeCentralSoftware.eeSwCentralBackboneIdIn;
    connection eeSwBackboneOtherZoneIdReadback
      connect eeOtherZoneSoftware.eeSwOtherZoneBackboneIdOut to eeCentralSoftware.eeSwCentralBackboneIdIn;
    connection eeSwDirectLinkIdReadback
      connect eeActuationSoftware.eeSwActDirectIdOut to eeCentralSoftware.eeSwCentralDirectIdIn;

    // Actuator output HAL hand-off to smart low-level vehicle actuators.
    connection eeSwActuatorSetpointToVehicle
      connect eeActuationSoftware.eeSwActSetpointOut to eeSmartVehicleActuatorsContext.eeSwActuatorTargetIn;
  }

  part vehicleNetworkSoftwareRealization : VehicleNetworkSoftwareRealization {
    doc /*
     * Software realization of the timed vehicle network as the Phase 8 views
     * draw it: the single usage of VehicleNetworkSoftwareRealization. It
     * depicts the software realization of vehicleNetwork and binds to
     * nothing.
     */
  }

  /* ─── Logical-to-software allocations (allocatedTo) ─── */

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
  allocation eeSwCmdCarrierToActZoneFirmware
    allocate VehicleNetworkLogicalSystem::commandCarrier
    to vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneGatewayFirmware;
  allocation eeSwClockSyncToActZoneFirmware
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneClockSyncFirmware;
  allocation eeSwBgCarrierToOtherZoneFirmware
    allocate VehicleNetworkLogicalSystem::backgroundCarrier
    to vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneBackgroundFirmware;
  allocation eeSwClockSyncToOtherZoneFirmware
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneClockSyncFirmware;
  allocation eeSwActuationEndToControlFirmware
    allocate VehicleNetworkLogicalSystem::actuationEnd
    to vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationControlFirmware;
  allocation eeSwClockSyncToActClockFirmware
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationClockSyncFirmware;

  /* ─── Software-to-compute-node assignments across all four compute nodes ─── */

  allocation eeAssignIdentityServiceToCentral : SoftwareToNodeAssignment
    allocate vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkIdentityRecorderService
    to vehicleNetworkEERealization::eeCentralComputer;
  allocation eeAssignGatewayServiceToCentral : SoftwareToNodeAssignment
    allocate vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkGatewayService
    to vehicleNetworkEERealization::eeCentralComputer;
  allocation eeAssignBackgroundServiceToCentral : SoftwareToNodeAssignment
    allocate vehicleNetworkSoftwareRealization::eeCentralSoftware::eeBackgroundTrafficService
    to vehicleNetworkEERealization::eeCentralComputer;
  allocation eeAssignClockSyncServiceToCentral : SoftwareToNodeAssignment
    allocate vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralClockSyncService
    to vehicleNetworkEERealization::eeCentralComputer;
  allocation eeAssignActZoneGatewayToActZone : SoftwareToNodeAssignment
    allocate vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneGatewayFirmware
    to vehicleNetworkEERealization::eeActuationZoneController;
  allocation eeAssignActZoneClockSyncToActZone : SoftwareToNodeAssignment
    allocate vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneClockSyncFirmware
    to vehicleNetworkEERealization::eeActuationZoneController;
  allocation eeAssignOtherZoneBgToOtherZone : SoftwareToNodeAssignment
    allocate vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneBackgroundFirmware
    to vehicleNetworkEERealization::eeOtherZoneController;
  allocation eeAssignOtherZoneClockSyncToOtherZone : SoftwareToNodeAssignment
    allocate vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneClockSyncFirmware
    to vehicleNetworkEERealization::eeOtherZoneController;
  allocation eeAssignActControlToActECU : SoftwareToNodeAssignment
    allocate vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationControlFirmware
    to vehicleNetworkEERealization::eeActuationECU;
  allocation eeAssignActClockSyncToActECU : SoftwareToNodeAssignment
    allocate vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationClockSyncFirmware
    to vehicleNetworkEERealization::eeActuationECU;

  /* ─── System-to-software signal mappings covering all ten software elements ─── */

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
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 production OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwCentralHalTxMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::commandCarrier
    to vehicleNetworkSoftwareRealization.eeCentralSoftware.eeNetworkGatewayService {
    item <'MAP-EE-SW-CENTRAL-HAL-TX'> eeSwCentralHalTxMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Outbound command hand-off from EENetworkGatewayService across
       * EECentralNetworkHAL onto the Ethernet backbone or direct CAN FD
       * link.
       */
      attribute :>> semanticSource = "EECommandPacket (high-priority IEEE 802.1Q VLAN PCP) or EECommandFrame carrying DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; encapsulation, VLAN PCP and detection parts are protocol fields, no vehicle signal";
      attribute :>> softwareContractArtifact = "EECentralNetworkHAL transmit interface (IEEE 1722 with VLAN PCP high-priority socket TX and SocketCAN CAN FD TX), candidate";
      attribute :>> softwareContractMessage = "EECommandPacket on the zone route or EECommandFrame on the direct route, candidate";
      attribute :>> softwareContractField = "eeCarriedFrame (eeSteeringAngleSignal, eeAccelerationSignal, issueTime, sequenceCount, checkValue), exact";
      attribute :>> dataTypeAndUnit = "24-byte CAN FD payload bytes plus IEEE 1722 and VLAN PCP headers; signal units as at boundary";
      attribute :>> timingQualityAndState = "one transmission per taken command on the configured route with high-priority strict queuing on Ethernet egress (REQ-EE-016, REQ-EE-017)";
      attribute :>> transformationRule = "route setting selects one outbound HAL channel per run (REQ-EE-013); command frame bytes leave unchanged (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target Ethernet VLAN PCP and CAN FD transmit drivers on EECentralNetworkHAL once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-014, REQ-EE-016, REQ-EE-017 and REQ-EE-020 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 production OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwCentralBgHalMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::backgroundCarrier
    to vehicleNetworkSoftwareRealization.eeCentralSoftware.eeBackgroundTrafficService {
    item <'MAP-EE-SW-CENTRAL-BG-HAL'> eeSwCentralBgHalMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Competing background Ethernet frames handed from
       * EEBackgroundTrafficService across EECentralNetworkHAL in the
       * lower-priority VLAN PCP class (REQ-EE-013, REQ-EE-015).
       */
      attribute :>> semanticSource = "EEBackgroundEthernetFrame taken from external vehicle-domain applications and sent to EECentralNetworkHAL in lower-priority IEEE 802.1Q VLAN PCP class: competing load traffic, no vehicle signal";
      attribute :>> softwareContractArtifact = "EECentralNetworkHAL lower-priority best-effort Ethernet transmit interface and traffic-class configuration, candidate";
      attribute :>> softwareContractMessage = "EEBackgroundEthernetFrame carrying bulk-burst and steady non-safety background flows, candidate";
      attribute :>> softwareContractField = "Ethernet frame payload, lower-priority VLAN PCP class and non-actuation destination address, candidate";
      attribute :>> dataTypeAndUnit = "natural byte counts and IEEE 802.1Q VLAN PCP class index, no vehicle signal unit";
      attribute :>> timingQualityAndState = "concurrent with driving commands on the Ethernet backbone in lower-priority class so background traffic never starves command packets";
      attribute :>> transformationRule = "tags competing frames in lower-priority best-effort class and confines destination away from actuation elements (REQ-EE-013, REQ-EE-015)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target lower-priority Ethernet egress on EEBackgroundTrafficService once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-013 and REQ-EE-015 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 production OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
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
      attribute :>> softwareContractArtifact = "EECentralNetworkHAL IEEE 802.1AS high-priority TX, direct CAN FD CanTSyn TX, and local clock-read interface of EECentralClockSyncService, candidate";
      attribute :>> softwareContractMessage = "EEEthernetClockSyncPacket, EECanClockSyncFrame and EESwLocalClockReading, candidate";
      attribute :>> softwareContractField = "sync domain, sequence counter, precise origin timestamp and local synchronized timestamp, candidate";
      attribute :>> dataTypeAndUnit = "timestamps in seconds on the vehicle shared time base (simulation time on the bench), no vehicle signal unit";
      attribute :>> timingQualityAndState = "periodic sync and follow-up transmission in high-priority VLAN PCP class and on direct CAN FD link; anchors all remote node clocks within 5 ms in magnitude of wall-clock time in shaped or direct-route runs without link loss, a 300 ms delay fault or clock-offset injection (REQ-EE-018)";
      attribute :>> transformationRule = "publishes central master time without adding clock offset; supplies synchronized take time to gateway service";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target IEEE 802.1AS and CanTSyn hardware clock-master drivers on EECentralClockSyncService once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-018 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 production OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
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
      attribute :>> semanticSource = "startup identity reports collected across EECentralNetworkHAL from all three remote compute nodes, timed network identity record file and EESwIdentityReady local gate: configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EENetworkIdentityRecorderService readback collector, run identity file writer and local readiness gate to EENetworkGatewayService, candidate";
      attribute :>> softwareContractMessage = "EENodeIdentityPacket (backbone), EENodeIdentityFrame (direct link), timed network identity record file and EESwIdentityReady, candidate";
      attribute :>> softwareContractField = "route, topology, build commit, source diff digest, configuration file SHA-256 digests including shaping and clock configs, external runtime settings and ready latch, exact";
      attribute :>> dataTypeAndUnit = "strings, hexadecimal SHA-256 digests and one boolean readiness event; no vehicle signal unit";
      attribute :>> timingQualityAndState = "once per run at startup, completing before EENetworkGatewayService takes the first driving command";
      attribute :>> transformationRule = "merges central, actuation zone controller, other zone controller and actuation ECU identity records unchanged and releases EESwIdentityReady once flushed";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target startup identity recorder paths on EENetworkIdentityRecorderService once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-023 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 production OS/RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwActZoneGatewayHalMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::commandCarrier
    to vehicleNetworkSoftwareRealization.eeActuationZoneSoftware.eeActuationZoneGatewayFirmware.eeSwActZoneFwFrameOut {
    item <'MAP-EE-SW-ACT-ZONE-GATEWAY-HAL'> eeSwActZoneGatewayHalMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * EEActuationZoneGatewayFirmware unpacks each command packet onto
       * the zone CAN FD bus unchanged across EEActuationZoneNetworkHAL
       * and emits startup identity packets (REQ-EE-014, REQ-EE-020,
       * REQ-EE-023).
       */
      attribute :>> semanticSource = "EECommandFrame unpacked unchanged across EEActuationZoneNetworkHAL carrying DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; detection parts and startup identity packets are protocol or configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EEActuationZoneNetworkHAL Ethernet RX/TX and zone CAN FD TX/RX driver interface and zone routing configuration, candidate";
      attribute :>> softwareContractMessage = "EECommandFrame (downlink command) and high-priority VLAN PCP EENodeIdentityPacket (startup readback covering actuation zone gateway, co-located clock-sync firmware and, on the zone route, actuation ECU), candidate";
      attribute :>> softwareContractField = "unpacked 24-byte EECommandFrame unchanged; eeCarriedIdentityFrame covering node gateway, clock-sync and zone-route actuation ECU identity at startup, exact";
      attribute :>> dataTypeAndUnit = "CAN FD payload bytes as built by the central computer; startup metadata carries no vehicle signal unit";
      attribute :>> timingQualityAndState = "one frame sent per received command packet with no command clock read; startup identity sent once before the first command";
      attribute :>> transformationRule = "strips only IEEE 1722 and VLAN PCP headers and repacks no command field or CRC-32 (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 MCU RTOS and zone-gateway drivers on EEActuationZoneGatewayFirmware once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-014, REQ-EE-016, REQ-EE-020 and REQ-EE-023 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 production MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwActZoneClockMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkSoftwareRealization.eeActuationZoneSoftware.eeActuationZoneClockSyncFirmware {
    item <'MAP-EE-SW-ACT-ZONE-CLOCK'> eeSwActZoneClockMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * IEEE 802.1AS follower and zone CAN FD CanTSyn Time Master contract on
       * EEActuationZoneClockSyncFirmware (REQ-EE-011, REQ-EE-018).
       */
      attribute :>> semanticSource = "IEEE 802.1AS packets received from the Ethernet backbone and CanTSyn Sync/Follow-Up frames sent onto the actuation zone CAN FD bus across EEActuationZoneNetworkHAL: protocol time-sync metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EEActuationZoneNetworkHAL IEEE 802.1AS RX and zone CAN FD CanTSyn TX driver interface and clock-sync configuration, candidate";
      attribute :>> softwareContractMessage = "EEEthernetClockSyncPacket (inbound) and EECanClockSyncFrame (outbound), candidate";
      attribute :>> softwareContractField = "gPTP sync timestamp and CanTSyn Sync/Follow-Up sequence counter and time base, candidate";
      attribute :>> dataTypeAndUnit = "timestamps in seconds on the vehicle shared time base (simulation time on the bench), no vehicle signal unit";
      attribute :>> timingQualityAndState = "holds actuation zone controller local clock offset within 5 ms in magnitude of wall-clock time in shaped or direct-route runs without link loss, a 300 ms delay fault or clock-offset injection (REQ-EE-018) and transmits periodic CanTSyn frames to the actuation ECU";
      attribute :>> transformationRule = "disciplines local node clock from IEEE 802.1AS without clock-offset injection and translates disciplined time into zone CanTSyn frames";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 MCU RTOS clock-sync drivers on EEActuationZoneClockSyncFirmware once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-018 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 production MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwOtherZoneBgHalMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::backgroundCarrier
    to vehicleNetworkSoftwareRealization.eeOtherZoneSoftware.eeOtherZoneBackgroundFirmware.eeSwOtherZoneFwBgOut {
    item <'MAP-EE-SW-OTHER-ZONE-BG-HAL'> eeSwOtherZoneBgHalMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Competing background Ethernet egress to the non-actuation sink and
       * pre-run startup identity emission on
       * EEOtherZoneBackgroundFirmware (REQ-EE-013, REQ-EE-015,
       * REQ-EE-023).
       */
      attribute :>> semanticSource = "lower-priority EEBackgroundEthernetFrame handed to the non-actuation sink and high-priority EENodeIdentityPacket sent at startup across EEOtherZoneNetworkHAL: non-safety load and configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EEOtherZoneNetworkHAL Ethernet background RX/TX and startup identity TX driver interface, candidate";
      attribute :>> softwareContractMessage = "EEBackgroundEthernetFrame (to non-actuation sink) and EENodeIdentityPacket (startup readback covering other zone background and co-located clock-sync firmware), candidate";
      attribute :>> softwareContractField = "background Ethernet payload bytes and startup eeCarriedIdentityFrame covering node background and clock-sync identity, candidate";
      attribute :>> dataTypeAndUnit = "natural byte counts and hexadecimal SHA-256 digests, no vehicle signal unit";
      attribute :>> timingQualityAndState = "hands received background Ethernet frames to the non-actuation sink supporting at least 80% of offered background bytes in every run without Ethernet backbone link loss (REQ-EE-015), without entering actuation paths; sends startup identity once before the first command";
      attribute :>> transformationRule = "passes competing background Ethernet frames solely to the non-actuation sink and exposes zero CAN FD or driving-command path (REQ-EE-013)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 MCU RTOS background-sink drivers on EEOtherZoneBackgroundFirmware once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-013, REQ-EE-015 and REQ-EE-023 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 production MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwOtherZoneClockMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkSoftwareRealization.eeOtherZoneSoftware.eeOtherZoneClockSyncFirmware.eeSwOtherZoneFwClockIn {
    item <'MAP-EE-SW-OTHER-ZONE-CLOCK'> eeSwOtherZoneClockMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * IEEE 802.1AS follower contract on EEOtherZoneClockSyncFirmware
       * across EEOtherZoneNetworkHAL (REQ-EE-011, REQ-EE-018).
       */
      attribute :>> semanticSource = "IEEE 802.1AS packets received from the Ethernet backbone across EEOtherZoneNetworkHAL: protocol time-sync metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EEOtherZoneNetworkHAL IEEE 802.1AS RX driver interface and clock-sync configuration, candidate";
      attribute :>> softwareContractMessage = "EEEthernetClockSyncPacket (inbound), candidate";
      attribute :>> softwareContractField = "gPTP domain, sequence counter and precise origin timestamp, candidate";
      attribute :>> dataTypeAndUnit = "timestamps in seconds on the vehicle shared time base (simulation time on the bench), no vehicle signal unit";
      attribute :>> timingQualityAndState = "holds other zone controller local clock offset within 5 ms in magnitude of wall-clock time in shaped or direct-route runs without link loss, a 300 ms delay fault or clock-offset injection (REQ-EE-018)";
      attribute :>> transformationRule = "disciplines local node clock from IEEE 802.1AS without clock-offset injection";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 MCU RTOS gPTP follower drivers on EEOtherZoneClockSyncFirmware once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-018 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 production MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwActuationInputHalMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::actuationEnd
    to vehicleNetworkSoftwareRealization.eeActuationSoftware.eeActuationControlFirmware {
    item <'MAP-EE-SW-ACTUATION-INPUT-HAL'> eeSwActuationInputHalMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Incoming CAN FD command frames, local synchronized clock check,
       * monotonic elapsed-time absence tracking and startup identity emission
       * on EEActuationControlFirmware (REQ-EE-019 to REQ-EE-023).
       */
      attribute :>> semanticSource = "EECommandFrame arriving across EEActuationNetworkHAL with DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; detection parts, EESwLocalClockReading, monotonic timer and startup EENodeIdentityFrame are protocol or configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EEActuationNetworkHAL dual-channel CAN FD RX/TX, local monotonic timer and synchronized clock interface, candidate";
      attribute :>> softwareContractMessage = "EECommandFrame (inbound), EESwLocalClockReading (local) and EENodeIdentityFrame (startup outbound covering actuation control and co-located CanTSyn clock-sync firmware), candidate";
      attribute :>> softwareContractField = "steeringAngle, acceleration, issueTime, sequenceCount, checkValue, synchronized arrival timestamp, monotonic elapsed time and node startup identity covering control and CanTSyn software, exact";
      attribute :>> dataTypeAndUnit = "steeringAngle in degrees; acceleration in m/s²; issueTime and arrival time in seconds on node clock; elapsed absence in monotonic seconds; sequenceCount uint32; checkValue CRC-32";
      attribute :>> timingQualityAndState = "checks command age across [-5 ms, +100 ms] against local synchronized clock; latches stop response once monotonic absence exceeds 200 ms (onset <= 300 ms)";
      attribute :>> transformationRule = "checks received CRC-32 over the other received parts without computing any detection part anew (REQ-EE-020), checks sequenceCount == referenceCount + 1 and age in [-5 ms, +100 ms], discards invalid frames and keeps monotonic absence independent of clock-offset steps";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 MCU RTOS validation and monotonic absence timer drivers on EEActuationControlFirmware once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-019 to REQ-EE-023 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 production MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwActuationOutputHalMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::actuationEnd
    to vehicleNetworkSoftwareRealization.eeActuationSoftware.eeActuationControlFirmware.eeSwActFwAppliedOut {
    item <'MAP-EE-SW-ACTUATION-OUTPUT-HAL'> eeSwActuationOutputHalMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Applied motion set-points handed from EEActuationControlFirmware
       * across EEActuationOutputHAL to smart low-level vehicle actuators
       * (REQ-EE-019, REQ-EE-021, REQ-EE-022).
       */
      attribute :>> semanticSource = "applied motion set-points typed by EESwActuatorMotionSetpoint with DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration (or 4 m/s² stop response)";
      attribute :>> softwareContractArtifact = "EEActuationOutputHAL actuator motion set-point interface consumed by smart low-level steering, drive and brake actuators, candidate";
      attribute :>> softwareContractMessage = "EESwActuatorMotionSetpoint, one update per valid command or latched stop response, candidate";
      attribute :>> softwareContractField = "eeSwSteeringAngleSignal, eeSwAccelerationSignal (alongside inherited steeringAngle and acceleration), exact";
      attribute :>> dataTypeAndUnit = "eeSwSteeringAngleSignal in degrees (positive left); eeSwAccelerationSignal in m/s² (negative decelerate)";
      attribute :>> timingQualityAndState = "updated immediately upon valid command arrival while absence <= 200 ms; nothing before first valid command; latched stop response (4 m/s² deceleration, held steering or 0°) from > 200 ms and <= 300 ms until run end";
      attribute :>> transformationRule = "direct motion set-point hand-off with no upstream vehicle speed input";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 target actuator interfaces on EEActuationOutputHAL once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-019, REQ-EE-021 and REQ-EE-022 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 production MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  allocation eeSwActuationClockMapping : SystemToSoftwareSignalMappingCandidate
    allocate VehicleNetworkLogicalSystem::clockSynchronizer
    to vehicleNetworkSoftwareRealization.eeActuationSoftware.eeActuationClockSyncFirmware.eeSwActClockReadingOut {
    item <'MAP-EE-SW-ACTUATION-CLOCK'> eeSwActuationClockMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * CanTSyn follower and local synchronized clock supply on
       * EEActuationClockSyncFirmware (REQ-EE-018, REQ-EE-019).
       */
      attribute :>> semanticSource = "CanTSyn Sync/Follow-Up frames received across EEActuationNetworkHAL and local EESwLocalClockReading handed to EEActuationControlFirmware: protocol time-sync metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EEActuationNetworkHAL CanTSyn RX driver interface and local synchronized clock provider to EEActuationControlFirmware, candidate";
      attribute :>> softwareContractMessage = "EECanClockSyncFrame (inbound) and EESwLocalClockReading (local outbound), candidate";
      attribute :>> softwareContractField = "CanTSyn sequence counter, time-master timestamp and local synchronized node clock reading, candidate";
      attribute :>> dataTypeAndUnit = "timestamps in seconds on the vehicle shared time base (simulation time on the bench), no vehicle signal unit";
      attribute :>> timingQualityAndState = "holds actuation ECU local clock offset within 5 ms in magnitude of wall-clock time in shaped or direct-route runs without link loss, a 300 ms delay fault or clock-offset injection (REQ-EE-018); reflects System 2 SC-EE-011 +150 ms or -150 ms clock-offset disturbances without altering monotonic absence timers";
      attribute :>> transformationRule = "disciplines local synchronized clock to active CAN FD CanTSyn Time Master and exposes synchronized readings to EEActuationControlFirmware";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind System 1 MCU RTOS CanTSyn follower drivers on EEActuationClockSyncFirmware once target platform selection closes gapEESwRuntimeNotSelected; bounded Linux testbed verification of REQ-EE-018 and SC-EE-011 is retained in BL-EE-002-P11";
      attribute :>> evidenceOrGap = "bounded Linux testbed verification retained in BL-EE-002-P11 (ee-timed-c2-20261206, commit eb23f669, DE4SDV_VehicleNetworkVerification); System 1 production MCU RTOS and hardware board bindings stay open (gapEESwRuntimeNotSelected, gapEEReferenceAdmissionOpen)";
    }
  }

  /* ─── What this software realization defines on framing and E/E records ─── */

  comment eePhase8SwNodeSoftwareDefined
    /*
     * This package defines ten single-responsibility software elements across
     * all four active compute nodes, execution runtime layers, five local HALs,
     * VSS port typing, startup identity gating, motion set-point output, and
     * ten SoftwareToNodeAssignment allocations. Concrete runtime selection
     * stays open in gapEESwRuntimeNotSelected.
     */

  comment eePhase8SwBaselinePreserved
    /*
     * EENetworkGatewayService, EEActuationZoneGatewayFirmware, and
     * EEActuationControlFirmware reuse the 24-byte CAN FD driving-command
     * frame, IEEE 1722 ACF_CAN encapsulation, direct S-CORE intake, and
     * DE4SDV_VSS_Extensions command signals without vehicle speed feedback.
     */

  comment eePhase8SwOutOfScopeKept
    /*
     * EESmartVehicleActuatorsContext and EENonActuationSinkContext are
     * sink-only with zero return paths. Startup identity readback adds no
     * runtime diagnostics or updates, and local node HALs keep
     * DE4SDV_SDVPlatformStack untouched.
     */

  /* ─── Open gaps of the software realization ─── */

  item gapEESwRuntimeNotSelected : IncrementGap {
    doc /*
     * EECentralSoftwareStack references generic main-side OSPlatformLayer
     * and EclipseSCORE layers. Both zone software stacks and
     * EEActuationSoftwareStack use abstract EEEmbeddedRuntimeLayer.
     * Phase 8 selects no concrete OS distribution, MCU RTOS or vehicle-target
     * hardware board. Runtime selection belongs to Phase 9 configuration and
     * Phase 10 software testbed realization.
     *
     * At the baseline decision: deferred to a later increment. Phase 10 uses
     * a Linux System 2 software-testbed runtime only. Concrete System 1 OS
     * distribution, MCU RTOS and vehicle-target hardware board selection
     * remain open.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }


  /* ─── Concerns and views of the software realization ─── */

  concern eeSoftwareStructureConcern : PhysicalStructureConcern {
    doc /*
     * System architects and developers need the software elements, execution
     * layers and node-level HAL boundaries on all four active compute nodes.
     * Those nodes are the central computer network side, both zone controllers
     * and the actuation ECU. This view shows them without redeclaring compute
     * nodes.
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
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkIdentityRecorderService;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkGatewayService;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeBackgroundTrafficService;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralClockSyncService;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneRuntime;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActZoneNetworkHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneGatewayFirmware;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneClockSyncFirmware;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeSwOtherZoneRuntime;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneNetworkHAL;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneBackgroundFirmware;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneClockSyncFirmware;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActRuntime;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationNetworkHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationOutputHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationControlFirmware;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationClockSyncFirmware;
    expose vehicleNetworkSoftwareRealization::eeSmartVehicleActuatorsContext;
    expose vehicleNetworkSoftwareRealization::eeNonActuationSinkContext;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    render asTreeDiagram;
  }

  concern eeSoftwareLogicalMappingConcern : PhysicalLogicalMappingConcern {
    doc /*
     * System architects and verification engineers need all five phase 7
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
      expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneGatewayFirmware;
      expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneClockSyncFirmware;
      expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneBackgroundFirmware;
      expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneClockSyncFirmware;
      expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationControlFirmware;
      expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationClockSyncFirmware;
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
     * Systems engineers and software developers need the software and local
     * HAL exchange paths across all four active compute nodes. Driving
     * commands flow from Eclipse S-CORE through the gateway service, local
     * HALs, actuation zone gateway firmware and actuation control firmware to
     * smart low-level actuators. Competing background traffic stays confined
     * to the background service and other zone controller. Clock
     * synchronization and startup identity readback cross all four nodes.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view eeVehicleNetworkSoftwareExchangeView {
    doc /*
     * Software and local node-level HAL exchange paths inside
     * vehicleNetworkSoftwareRealization (eeSoftwareExchangeConcern).
     * They cover S-CORE command ingress, startup identity readiness gating,
     * both driving-command routes and isolated competing background traffic.
     * They also cover IEEE 802.1AS and CanTSyn clock synchronization, local
     * synchronized clock supply, three-node startup identity readback and
     * actuator motion set-point output. Each edge joins an out port to an in
     * port of the same typed item.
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
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalBackboneCmdTxIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalBackboneCmdTxOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalBackboneBgTxIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalBackboneBgTxOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalBackboneClkTxIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalBackboneClkTxOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalDirectCmdTxIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalDirectCmdTxOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalDirectClkTxIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalDirectClkTxOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalBackboneIdRxIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalBackboneIdRxOut;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalDirectIdRxIn;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalDirectIdRxOut;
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
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwGwToBackboneHAL;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwGwToDirectHAL;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwBgToBackboneHAL;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwClkToBackboneHAL;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwClkToDirectHAL;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwBackboneIdFromHAL;
    expose vehicleNetworkSoftwareRealization::eeCentralSoftware::eeSwDirectIdFromHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBackboneCmdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBusCmdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBackboneClkIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBusClkOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBusIdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBackboneIdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActZoneNetworkHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActZoneNetworkHAL::eeSwActZoneHalBackboneCmdRxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActZoneNetworkHAL::eeSwActZoneHalBackboneCmdRxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActZoneNetworkHAL::eeSwActZoneHalBusCmdTxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActZoneNetworkHAL::eeSwActZoneHalBusCmdTxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActZoneNetworkHAL::eeSwActZoneHalBackboneClkRxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActZoneNetworkHAL::eeSwActZoneHalBackboneClkRxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActZoneNetworkHAL::eeSwActZoneHalBusClkTxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActZoneNetworkHAL::eeSwActZoneHalBusClkTxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActZoneNetworkHAL::eeSwActZoneHalBusIdRxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActZoneNetworkHAL::eeSwActZoneHalBusIdRxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActZoneNetworkHAL::eeSwActZoneHalBackboneIdTxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActZoneNetworkHAL::eeSwActZoneHalBackboneIdTxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneGatewayFirmware;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneGatewayFirmware::eeSwActZoneFwCmdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneGatewayFirmware::eeSwActZoneFwFrameOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneGatewayFirmware::eeSwActZoneFwBusIdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneGatewayFirmware::eeSwActZoneFwBackboneIdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneClockSyncFirmware;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneClockSyncFirmware::eeSwActZoneFwClkIn;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeActuationZoneClockSyncFirmware::eeSwActZoneFwCanClkOut;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneCmdFromHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneFrameToHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneClkFromHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneCanClkToHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBusIdFromHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::eeSwActZoneBackboneIdToHAL;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeSwOtherZoneBackboneBgIn;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeSwOtherZoneSinkBgOut;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeSwOtherZoneBackboneClkIn;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeSwOtherZoneBackboneIdOut;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneNetworkHAL;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneNetworkHAL::eeSwOtherZoneHalBackboneBgRxIn;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneNetworkHAL::eeSwOtherZoneHalBackboneBgRxOut;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneNetworkHAL::eeSwOtherZoneHalSinkBgTxIn;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneNetworkHAL::eeSwOtherZoneHalSinkBgTxOut;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneNetworkHAL::eeSwOtherZoneHalBackboneClkRxIn;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneNetworkHAL::eeSwOtherZoneHalBackboneClkRxOut;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneNetworkHAL::eeSwOtherZoneHalBackboneIdTxIn;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneNetworkHAL::eeSwOtherZoneHalBackboneIdTxOut;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneBackgroundFirmware;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneBackgroundFirmware::eeSwOtherZoneFwBgIn;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneBackgroundFirmware::eeSwOtherZoneFwBgOut;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneBackgroundFirmware::eeSwOtherZoneFwBackboneIdOut;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneClockSyncFirmware;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeOtherZoneClockSyncFirmware::eeSwOtherZoneFwClockIn;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeSwOtherZoneBgFromHAL;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeSwOtherZoneBgToHAL;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeSwOtherZoneClkFromHAL;
    expose vehicleNetworkSoftwareRealization::eeOtherZoneSoftware::eeSwOtherZoneIdToHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActZoneCmdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActDirectCmdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActZoneClkIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActDirectClkIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActZoneIdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActDirectIdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActSetpointOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationNetworkHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalZoneCmdRxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalZoneCmdRxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalDirectCmdRxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalDirectCmdRxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalZoneClkRxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalZoneClkRxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalDirectClkRxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalDirectClkRxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalZoneIdTxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalZoneIdTxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalDirectIdTxIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalDirectIdTxOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationOutputHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationOutputHAL::eeSwActOutHalIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationOutputHAL::eeSwActOutHalOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationControlFirmware;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationControlFirmware::eeSwActFwZoneCmdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationControlFirmware::eeSwActFwDirectCmdIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationControlFirmware::eeSwActFwLocalClockIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationControlFirmware::eeSwActFwZoneIdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationControlFirmware::eeSwActFwDirectIdOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationControlFirmware::eeSwActFwAppliedOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationClockSyncFirmware;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationClockSyncFirmware::eeSwActClkZoneIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationClockSyncFirmware::eeSwActClkDirectIn;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeActuationClockSyncFirmware::eeSwActClockReadingOut;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActZoneCmdFromHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActDirectCmdFromHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActZoneClkFromHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActDirectClkFromHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActLocalClockToControl;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActAppliedToOutputHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActZoneIdToHAL;
    expose vehicleNetworkSoftwareRealization::eeActuationSoftware::eeSwActDirectIdToHAL;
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
    expose vehicleNetworkSoftwareRealization::eeSwBackboneClkToOtherZone;
    expose vehicleNetworkSoftwareRealization::eeSwZoneBusClkToActECU;
    expose vehicleNetworkSoftwareRealization::eeSwDirectLinkClkToActECU;
    expose vehicleNetworkSoftwareRealization::eeSwZoneBusIdReadback;
    expose vehicleNetworkSoftwareRealization::eeSwBackboneActZoneIdReadback;
    expose vehicleNetworkSoftwareRealization::eeSwBackboneOtherZoneIdReadback;
    expose vehicleNetworkSoftwareRealization::eeSwDirectLinkIdReadback;
    expose vehicleNetworkSoftwareRealization::eeSwActuatorSetpointToVehicle;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::InterfaceUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    render asInterconnectionDiagram;
  }
}
