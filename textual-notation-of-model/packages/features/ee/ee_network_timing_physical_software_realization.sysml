/*
 * DE4SDV E/E vehicle-network timing physical software realization.
 *
 * INC-EE-002, phase 8 (second package): the software realization of the timed
 * zonal vehicle network. Which software elements, execution layers and local
 * node-level hardware abstraction boundaries realize the five logical elements
 * of phase 7 on the four compute nodes declared by the E/E realization?
 *
 * Decisions carried into this package (owner decisions of 2026-12-05):
 *
 * - Two-package phase 8 split: DE4SDV_EENetworkTimingPhysicalEERealization
 *   declares the four compute nodes, four links, wire frames and priority and
 *   clock-synchronization protocols. This software realization imports those
 *   four compute nodes without redeclaring them. It assigns every software
 *   element to its compute node by a typed SoftwareToNodeAssignment
 *   allocation (structural placement only). All four compute nodes receive
 *   explicit software assignments.
 * - Traffic shaping and command carriage: Ethernet egress enforces IEEE 802.1Q
 *   strict-priority queuing with VLAN Priority Code Point (PCP) classes.
 *   Driving-command IEEE 1722 packets, IEEE 802.1AS clock-sync packets and
 *   pre-run startup identity packets use the high-priority class. Competing
 *   non-safety background Ethernet frames use the lower-priority best-effort
 *   class. No vehicle signal broker sits between the Eclipse S-CORE take and
 *   the 24-byte CAN FD command frame (ALT-EE-VSSBROKER-001). Every element
 *   keeps all three detection parts unchanged (REQ-EE-020).
 * - Node clock synchronization: IEEE 802.1AS (gPTP) runs across the Ethernet
 *   backbone and AUTOSAR-style CAN FD time synchronization (CanTSyn Sync and
 *   Follow-Up frames) runs on CAN FD across all four compute nodes
 *   (REQ-EE-011, REQ-EE-018). Dedicated clock-synchronization software on each
 *   node disciplines local synchronized time and keeps monotonic elapsed time
 *   separate for the stop-response absence check (REQ-EE-022).
 * - Startup identity readback: before the network gateway service takes a
 *   run's first driving command, software on all three remote compute nodes
 *   sends startup identity frames across local HALs and existing links
 *   (REQ-EE-023). Once the identity recorder service flushes the timed network
 *   identity record file, it releases EETimedSwIdentityReady to gate command
 *   intake.
 * - Actuation output contract: the actuation control firmware hands applied
 *   steering angle and acceleration motion set-points across a local actuator
 *   output HAL directly to smart low-level vehicle actuators. The stop
 *   response outputs 4 m/s² deceleration with held steering angle, or 0°
 *   before any valid command (REQ-EE-022). No vehicle speed input enters this
 *   boundary (eeTimingSensorFeedbackOutOfScope).
 * - Local node-level HAL boundary: each compute node separates its software
 *   from node hardware through a local HAL in this package without altering
 *   DE4SDV_SDVPlatformStack. The central computer's network side runs on
 *   main-side OSPlatformLayer and EclipseSCORE above EETimedCentralNetworkHAL.
 *   Both zone controllers and the actuation ECU run on an MCU-class embedded
 *   runtime layer (EETimedEmbeddedRuntimeLayer) above local node HALs.
 *
 * Software structure and placement:
 *
 * - Ten single-responsibility software elements inside the
 *   #PhysicalSoftwareRealization root realize the five phase 7 logical
 *   elements across all four compute nodes.
 * - On eeTimedCentralComputer: EETimedNetworkIdentityRecorderService carries
 *   eeTimedIdentityRecorder, EETimedNetworkGatewayService carries
 *   eeTimedCommandCarrier, EETimedBackgroundTrafficService carries
 *   eeTimedBackgroundCarrier and EETimedCentralClockSyncService carries
 *   eeTimedClockSynchronizer.
 * - On eeTimedActuationZoneController: EETimedActuationZoneGatewayFirmware
 *   carries eeTimedCommandCarrier and EETimedActuationZoneClockSyncFirmware
 *   carries eeTimedClockSynchronizer.
 * - On eeTimedOtherZoneController: EETimedOtherZoneBackgroundFirmware carries
 *   eeTimedBackgroundCarrier and EETimedOtherZoneClockSyncFirmware carries
 *   eeTimedClockSynchronizer.
 * - On eeTimedActuationECU: EETimedActuationControlFirmware carries
 *   eeTimedActuationEnd and EETimedActuationClockSyncFirmware carries
 *   eeTimedClockSynchronizer.
 * - VSS at software ports: DrivingCommandEventPayload, EETimedCommandFrame and
 *   EETimedSwActuatorMotionSetpoint carry
 *   Vehicle_ADAS_Driving_Command_SteeringAngle and
 *   Vehicle_ADAS_Driving_Command_Acceleration from DE4SDV_VSS_Extensions.
 *   Detection parts, background frames, clock-sync frames, local clock
 *   readings, startup identity records and readiness signals are protocol or
 *   configuration items, no vehicle signals. No new VSS extension is added.
 *
 * Alternatives recorded and not selected:
 *
 * - ALT-EE-TIMED-SW-STACKHAL-001: adding an MCU HAL variation layer directly
 *   into DE4SDV_SDVPlatformStack. The shared product-line stack covers one
 *   central SoC without E/E topology variability (eeTimingVariabilityOutOfScope).
 * - ALT-EE-TIMED-SW-SPEEDLOOP-001: feeding vehicle speed back into the
 *   actuation ECU for a closed-loop wheel-torque or brake-pressure controller.
 *   Upstream CAN sensor data stays out of scope
 *   (eeTimingSensorFeedbackOutOfScope), and smart low-level actuators consume
 *   motion set-points directly.
 * - Inherited non-selections remain unselected: ALT-EE-VSSBROKER-001,
 *   ALT-EE-TIMING-QBV-001, ALT-EE-TIMING-QAV-001 and ALT-EE-TIMING-NOSYNC-001.
 *
 * All four node software stacks belong to System 1. The Eclipse S-CORE command
 * source, external background-traffic source, smart low-level vehicle
 * actuators and non-actuation sink sit outside as System 1 context elements.
 * The Linux software testbed stands in for them as System 2, and no part here
 * models a bench host. An allocation or SoftwareToNodeAssignment here is a
 * structural responsibility or placement relation only. It makes no
 * deployment, execution, scheduling, safety isolation or runtime claim. A
 * signal mapping makes no interoperability claim. Nothing in this package
 * claims that a requirement is met or that a verification case ran. No
 * hardware timing, safety, freedom-from-interference, compliance or
 * product-line admission claim holds here.
 */
package DE4SDV_EENetworkTimingPhysicalSoftwareRealization {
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
  private import DE4SDV_EENetworkTimingFraming::EETimedVehicleNetworkSystem;
  private import DE4SDV_EENetworkTimingFraming::asmEETimingBuildsOnINC001Baseline;
  private import DE4SDV_EENetworkTimingFraming::eeTimingSensorFeedbackOutOfScope;
  private import DE4SDV_EENetworkTimingFraming::eeTimingDiagnosticsOtaOutOfScope;
  private import DE4SDV_EENetworkTimingFraming::eeTimingVariabilityOutOfScope;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedActuationOutput;
  private import DE4SDV_EENetworkTimingLogicalArchitecture::EETimedVehicleNetworkLogicalSystem;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::eeTimedVehicleNetworkPhysicalSystem;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedBoundaryCommandIn;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedBoundaryCompetingTrafficIn;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedCommandPacketOut;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedCommandPacketIn;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedCommandFrameOut;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedCommandFrameIn;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedBackgroundFrameOut;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedBackgroundFrameIn;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedEthernetClockSyncOut;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedEthernetClockSyncIn;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedCanClockSyncOut;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedCanClockSyncIn;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedNodeIdentityPacketOut;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedNodeIdentityPacketIn;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedNodeIdentityFrameOut;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedNodeIdentityFrameIn;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::gapEETimedConfigurationNamedByRole;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::gapEETimedNodeSoftwareOpen;
  private import DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_Acceleration;
  private import DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_SteeringAngle;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* ─── Software-contract items and ports added by this package ─── */

  item def EETimedSwIdentityReady {
    doc /*
     * Local startup readiness signal on the central computer (REQ-EE-023).
     * EETimedNetworkIdentityRecorderService collects startup identity reports
     * from all three remote compute nodes and writes the timed network
     * identity record file. Once flushed, it releases this signal so
     * EETimedNetworkGatewayService can take the run's first driving command.
     * Local process coordination, no vehicle signal
     * (MAP-EE-TIMED-SW-IDENTITY-READBACK).
     */
  }

  item def EETimedSwLocalClockReading {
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

  item def EETimedSwActuatorMotionSetpoint :> EETimedActuationOutput {
    doc /*
     * Applied motion set-points crossing EETimedActuationOutputHAL to smart
     * low-level vehicle actuators. They carry steering angle and acceleration
     * from the last valid driving command. In a stop response, they carry
     * 4 m/s² deceleration with held steering angle, or 0° before any valid
     * command (REQ-EE-022). Beside the inherited phase 6 quantities, two
     * attributes carry DE4SDV_VSS_Extensions command signals.
     * eeTimedSwSteeringAngleSignal holds steering angle in degrees, positive
     * to the left. eeTimedSwAccelerationSignal holds acceleration in m/s²,
     * negative to decelerate. Carries no detection part and needs no vehicle
     * speed input (MAP-EE-TIMED-SW-ACTUATION-OUTPUT-HAL).
     */
    attribute eeTimedSwSteeringAngleSignal : Vehicle_ADAS_Driving_Command_SteeringAngle;
    attribute eeTimedSwAccelerationSignal : Vehicle_ADAS_Driving_Command_Acceleration;
  }

  port def EETimedSwIdentityReadyOut {
    doc /*
     * Startup readiness output leaving EETimedNetworkIdentityRecorderService
     * once the timed network identity record file is flushed.
     */
    out item eeTimedSwIdentityReady : EETimedSwIdentityReady;
  }

  port def EETimedSwIdentityReadyIn {
    doc /*
     * Startup readiness input gating EETimedNetworkGatewayService before it
     * takes a run's first driving command.
     */
    in item eeTimedSwIdentityReady : EETimedSwIdentityReady;
  }

  port def EETimedSwLocalClockReadingOut {
    doc /*
     * Node-local synchronized clock reading leaving a node's
     * clock-synchronization software.
     */
    out item eeTimedSwLocalClockReading : EETimedSwLocalClockReading;
  }

  port def EETimedSwLocalClockReadingIn {
    doc /*
     * Node-local synchronized clock reading entering gateway or actuation
     * control software on the same compute node.
     */
    in item eeTimedSwLocalClockReading : EETimedSwLocalClockReading;
  }

  port def EETimedSwActuatorSetpointOut {
    doc /*
     * Applied motion set-points leaving EETimedActuationControlFirmware or
     * EETimedActuationOutputHAL toward smart low-level vehicle actuators.
     */
    out item eeTimedSwActuatorSetpoint : EETimedSwActuatorMotionSetpoint;
  }

  port def EETimedSwActuatorSetpointIn {
    doc /*
     * Applied motion set-points entering EETimedActuationOutputHAL or smart
     * low-level vehicle actuators.
     */
    in item eeTimedSwActuatorSetpoint : EETimedSwActuatorMotionSetpoint;
  }

  /* ─── Execution runtime and local node-level HAL layers (no allocation) ─── */

  part def EETimedEmbeddedRuntimeLayer :> ExecutionRuntime {
    doc /*
     * Abstract microcontroller embedded runtime and basic software layer for
     * both zone controllers and the actuation ECU. It covers task scheduling,
     * timer services and interrupt handling without selecting a concrete RTOS
     * or target hardware board (gapEETimedSwRuntimeNotSelected). Carries no
     * logical element and receives no logical allocation.
     */
  }

  part def EETimedCentralNetworkHAL {
    doc /*
     * Local node-level network and clock HAL on the central computer's network
     * side. It isolates central vehicle-network services from IEEE 1722
     * Ethernet drivers, IEEE 802.1Q VLAN PCP egress queuing, IEEE 802.1AS
     * timestamping and direct CAN FD drivers. It carries command, background,
     * clock-sync and startup identity items unchanged and computes no
     * detection part (REQ-EE-020). Carries no logical element and receives no
     * logical allocation.
     */
    port eeTimedSwCentralHalBackboneCmdTxIn : EETimedCommandPacketIn;
    port eeTimedSwCentralHalBackboneCmdTxOut : EETimedCommandPacketOut;
    port eeTimedSwCentralHalBackboneBgTxIn : EETimedBackgroundFrameIn;
    port eeTimedSwCentralHalBackboneBgTxOut : EETimedBackgroundFrameOut;
    port eeTimedSwCentralHalBackboneClkTxIn : EETimedEthernetClockSyncIn;
    port eeTimedSwCentralHalBackboneClkTxOut : EETimedEthernetClockSyncOut;
    port eeTimedSwCentralHalDirectCmdTxIn : EETimedCommandFrameIn;
    port eeTimedSwCentralHalDirectCmdTxOut : EETimedCommandFrameOut;
    port eeTimedSwCentralHalDirectClkTxIn : EETimedCanClockSyncIn;
    port eeTimedSwCentralHalDirectClkTxOut : EETimedCanClockSyncOut;
    port eeTimedSwCentralHalBackboneIdRxIn : EETimedNodeIdentityPacketIn;
    port eeTimedSwCentralHalBackboneIdRxOut : EETimedNodeIdentityPacketOut;
    port eeTimedSwCentralHalDirectIdRxIn : EETimedNodeIdentityFrameIn;
    port eeTimedSwCentralHalDirectIdRxOut : EETimedNodeIdentityFrameOut;
  }

  part def EETimedActuationZoneNetworkHAL {
    doc /*
     * Local node-level network and clock HAL on the actuation zone controller.
     * It abstracts Ethernet IEEE 1722, IEEE 802.1Q VLAN PCP and IEEE 802.1AS
     * drivers plus zone CAN FD and CanTSyn drivers. It exposes zero competing
     * background traffic port (REQ-EE-013), carries items unchanged and
     * computes no detection part (REQ-EE-020). Carries no logical element and
     * receives no logical allocation.
     */
    port eeTimedSwActZoneHalBackboneCmdRxIn : EETimedCommandPacketIn;
    port eeTimedSwActZoneHalBackboneCmdRxOut : EETimedCommandPacketOut;
    port eeTimedSwActZoneHalBusCmdTxIn : EETimedCommandFrameIn;
    port eeTimedSwActZoneHalBusCmdTxOut : EETimedCommandFrameOut;
    port eeTimedSwActZoneHalBackboneClkRxIn : EETimedEthernetClockSyncIn;
    port eeTimedSwActZoneHalBackboneClkRxOut : EETimedEthernetClockSyncOut;
    port eeTimedSwActZoneHalBusClkTxIn : EETimedCanClockSyncIn;
    port eeTimedSwActZoneHalBusClkTxOut : EETimedCanClockSyncOut;
    port eeTimedSwActZoneHalBusIdRxIn : EETimedNodeIdentityFrameIn;
    port eeTimedSwActZoneHalBusIdRxOut : EETimedNodeIdentityFrameOut;
    port eeTimedSwActZoneHalBackboneIdTxIn : EETimedNodeIdentityPacketIn;
    port eeTimedSwActZoneHalBackboneIdTxOut : EETimedNodeIdentityPacketOut;
  }

  part def EETimedOtherZoneNetworkHAL {
    doc /*
     * Local node-level network and clock HAL on the other zone controller. It
     * abstracts lower-priority competing background Ethernet ingress and
     * non-actuation sink egress, IEEE 802.1AS ingress and high-priority
     * startup identity egress. It exposes zero driving-command port and zero
     * CAN FD item port (REQ-EE-013). Carries no logical element and receives
     * no logical allocation.
     */
    port eeTimedSwOtherZoneHalBackboneBgRxIn : EETimedBackgroundFrameIn;
    port eeTimedSwOtherZoneHalBackboneBgRxOut : EETimedBackgroundFrameOut;
    port eeTimedSwOtherZoneHalSinkBgTxIn : EETimedBackgroundFrameIn;
    port eeTimedSwOtherZoneHalSinkBgTxOut : EETimedBackgroundFrameOut;
    port eeTimedSwOtherZoneHalBackboneClkRxIn : EETimedEthernetClockSyncIn;
    port eeTimedSwOtherZoneHalBackboneClkRxOut : EETimedEthernetClockSyncOut;
    port eeTimedSwOtherZoneHalBackboneIdTxIn : EETimedNodeIdentityPacketIn;
    port eeTimedSwOtherZoneHalBackboneIdTxOut : EETimedNodeIdentityPacketOut;
  }

  part def EETimedActuationNetworkHAL {
    doc /*
     * Local node-level dual-channel CAN FD and clock HAL on the actuation ECU.
     * It abstracts zone-bus and direct-link CAN FD drivers, CanTSyn receive
     * access and monotonic elapsed local time readback independent of
     * synchronized clock steps (REQ-EE-022). It exposes zero competing
     * background traffic port (REQ-EE-013) and computes no detection part
     * (REQ-EE-020). Carries no logical element and receives no logical
     * allocation.
     */
    port eeTimedSwActHalZoneCmdRxIn : EETimedCommandFrameIn;
    port eeTimedSwActHalZoneCmdRxOut : EETimedCommandFrameOut;
    port eeTimedSwActHalDirectCmdRxIn : EETimedCommandFrameIn;
    port eeTimedSwActHalDirectCmdRxOut : EETimedCommandFrameOut;
    port eeTimedSwActHalZoneClkRxIn : EETimedCanClockSyncIn;
    port eeTimedSwActHalZoneClkRxOut : EETimedCanClockSyncOut;
    port eeTimedSwActHalDirectClkRxIn : EETimedCanClockSyncIn;
    port eeTimedSwActHalDirectClkRxOut : EETimedCanClockSyncOut;
    port eeTimedSwActHalZoneIdTxIn : EETimedNodeIdentityFrameIn;
    port eeTimedSwActHalZoneIdTxOut : EETimedNodeIdentityFrameOut;
    port eeTimedSwActHalDirectIdTxIn : EETimedNodeIdentityFrameIn;
    port eeTimedSwActHalDirectIdTxOut : EETimedNodeIdentityFrameOut;
  }

  part def EETimedActuationOutputHAL {
    doc /*
     * Local node-level actuator output HAL on the actuation ECU. It hands
     * applied steering angle and acceleration motion set-points from
     * EETimedActuationControlFirmware to smart low-level vehicle actuators. It
     * needs no vehicle speed input inside INC-EE-002
     * (eeTimingSensorFeedbackOutOfScope). Carries no logical element and
     * receives no logical allocation.
     */
    port eeTimedSwActOutHalIn : EETimedSwActuatorSetpointIn;
    port eeTimedSwActOutHalOut : EETimedSwActuatorSetpointOut;
  }

  /* ─── The ten single-responsibility software elements ─── */

  part def EETimedNetworkIdentityRecorderService {
    doc /*
     * Carries eeTimedIdentityRecorder on the central computer as a standalone
     * Eclipse S-CORE service on the main-side OS (REQ-EE-023). It starts
     * before EETimedNetworkGatewayService takes any driving command. It
     * collects pre-run startup identity reports from all three remote compute
     * nodes through EETimedCentralNetworkHAL. It combines them with central
     * build commit, source diff, shaping, clock and route configuration
     * SHA-256 digests and external runtime settings. It writes the timed
     * network identity record file as a System 1 self-report that System 2
     * only reads. Once flushed, it releases EETimedSwIdentityReady to
     * EETimedNetworkGatewayService. Assigned to eeTimedCentralComputer via
     * SoftwareToNodeAssignment. On the bench, a testbed process stands in for
     * it.
     */
    port eeTimedSwRecBackboneIdIn : EETimedNodeIdentityPacketIn;
    port eeTimedSwRecDirectIdIn : EETimedNodeIdentityFrameIn;
    port eeTimedSwRecReadyOut : EETimedSwIdentityReadyOut;
  }

  part def EETimedNetworkGatewayService {
    doc /*
     * Carries eeTimedCommandCarrier on the central computer as an Eclipse
     * S-CORE mw::com gateway service on the main-side OS. After receiving
     * EETimedSwIdentityReady, it takes each DrivingCommandEventPayload solely
     * from the Eclipse S-CORE path (REQ-EE-012). It reads synchronized take
     * time from EETimedCentralClockSyncService for carriage-delay bounds
     * (REQ-EE-016). It builds one 24-byte EETimedCommandFrame unchanged with
     * no vehicle signal broker and no recomputed detection part (REQ-EE-020).
     * By route configuration, it sends either a high-priority VLAN PCP
     * EETimedCommandPacket onto the Ethernet backbone or an
     * EETimedCommandFrame onto the direct link (REQ-EE-014, REQ-EE-016,
     * REQ-EE-017). Assigned to eeTimedCentralComputer via
     * SoftwareToNodeAssignment. On the bench, a testbed process stands in for
     * it.
     */
    port eeTimedSwGwReadyIn : EETimedSwIdentityReadyIn;
    port eeTimedSwGwScoreCmdIn : EETimedBoundaryCommandIn;
    port eeTimedSwGwLocalClockIn : EETimedSwLocalClockReadingIn;
    port eeTimedSwGwBackboneCmdOut : EETimedCommandPacketOut;
    port eeTimedSwGwDirectCmdOut : EETimedCommandFrameOut;
  }

  part def EETimedBackgroundTrafficService {
    doc /*
     * Carries eeTimedBackgroundCarrier on the central computer as a separate
     * non-safety service on the main-side OS (REQ-EE-013, REQ-EE-015). It
     * takes competing bulk-burst and steady Ethernet frames from external
     * vehicle-domain applications at eeTimedSwBgBoundaryIn. It tags each frame
     * in the lower-priority IEEE 802.1Q VLAN PCP best-effort class and hands
     * it to EETimedCentralNetworkHAL for the Ethernet backbone. It connects to
     * neither driving-command carriage nor clock synchronization. Assigned to
     * eeTimedCentralComputer via SoftwareToNodeAssignment. On the bench, a
     * testbed process stands in for it.
     */
    port eeTimedSwBgBoundaryIn : EETimedBoundaryCompetingTrafficIn;
    port eeTimedSwBgBackboneOut : EETimedBackgroundFrameOut;
  }

  part def EETimedCentralClockSyncService {
    doc /*
     * Carries eeTimedClockSynchronizer on the central computer on the
     * main-side OS (REQ-EE-011, REQ-EE-018). It acts as IEEE 802.1AS (gPTP)
     * Ethernet Grandmaster and direct CAN FD CanTSyn Time Master. It sends
     * high-priority VLAN PCP EETimedEthernetClockSyncPacket messages over the
     * Ethernet backbone and EETimedCanClockSyncFrame messages over the direct
     * CAN FD link through EETimedCentralNetworkHAL. It also supplies local
     * synchronized EETimedSwLocalClockReading values to
     * EETimedNetworkGatewayService. Assigned to eeTimedCentralComputer via
     * SoftwareToNodeAssignment. On the bench, a testbed process stands in for
     * it.
     */
    port eeTimedSwCentralClkBackboneOut : EETimedEthernetClockSyncOut;
    port eeTimedSwCentralClkDirectOut : EETimedCanClockSyncOut;
    port eeTimedSwCentralClkLocalOut : EETimedSwLocalClockReadingOut;
  }

  part def EETimedActuationZoneGatewayFirmware {
    doc /*
     * Carries eeTimedCommandCarrier on the actuation zone controller above
     * EETimedEmbeddedRuntimeLayer and EETimedActuationZoneNetworkHAL. It takes
     * each high-priority EETimedCommandPacket from the Ethernet backbone and
     * unpacks the carried EETimedCommandFrame onto the zone CAN FD bus
     * unchanged (REQ-EE-014, REQ-EE-020). It repacks nothing, computes no
     * detection part anew and receives zero competing background frames
     * (REQ-EE-013). At startup before the first command, it builds this node's
     * combined startup identity frame covering gateway and co-located
     * clock-sync software and configuration. It encapsulates that frame and,
     * on the zone route, the actuation ECU's frame. It sends those
     * high-priority VLAN PCP EETimedNodeIdentityPacket messages toward the
     * central computer (REQ-EE-023). Assigned to
     * eeTimedActuationZoneController via SoftwareToNodeAssignment. On the
     * bench, a testbed process stands in for it.
     */
    port eeTimedSwActZoneFwCmdIn : EETimedCommandPacketIn;
    port eeTimedSwActZoneFwFrameOut : EETimedCommandFrameOut;
    port eeTimedSwActZoneFwBusIdIn : EETimedNodeIdentityFrameIn;
    port eeTimedSwActZoneFwBackboneIdOut : EETimedNodeIdentityPacketOut;
  }

  part def EETimedActuationZoneClockSyncFirmware {
    doc /*
     * Carries eeTimedClockSynchronizer on the actuation zone controller above
     * EETimedEmbeddedRuntimeLayer and EETimedActuationZoneNetworkHAL
     * (REQ-EE-011, REQ-EE-018). In shaped or direct-route runs without link
     * loss, a 300 ms delay fault or clock-offset injection, it follows
     * IEEE 802.1AS from the Ethernet backbone. That holds local clock offset
     * within 5 ms in magnitude of wall-clock time. It acts as zone CAN FD
     * CanTSyn Time Master, sending EETimedCanClockSyncFrame messages across
     * EETimedActuationZoneNetworkHAL to the actuation ECU. Its build and
     * IEEE 802.1AS and CanTSyn configuration identity reports through the
     * co-located gateway firmware at startup (REQ-EE-023). Assigned to
     * eeTimedActuationZoneController via SoftwareToNodeAssignment. On the
     * bench, a testbed process stands in for it.
     */
    port eeTimedSwActZoneFwClkIn : EETimedEthernetClockSyncIn;
    port eeTimedSwActZoneFwCanClkOut : EETimedCanClockSyncOut;
  }

  part def EETimedOtherZoneBackgroundFirmware {
    doc /*
     * Carries eeTimedBackgroundCarrier on the other zone controller above
     * EETimedEmbeddedRuntimeLayer and EETimedOtherZoneNetworkHAL (REQ-EE-013,
     * REQ-EE-015). It takes lower-priority competing background Ethernet
     * frames from the backbone and hands them across the non-actuation
     * boundary to the non-actuation sink. It receives zero driving commands
     * and exchanges zero items on its CAN FD bus. At startup before the first
     * command, it sends this node's combined high-priority VLAN PCP
     * EETimedNodeIdentityPacket over the Ethernet backbone (REQ-EE-023). That
     * identity covers both background and co-located clock-sync software and
     * configuration. Assigned to eeTimedOtherZoneController via
     * SoftwareToNodeAssignment. On the bench, a testbed process stands in for
     * it.
     */
    port eeTimedSwOtherZoneFwBgIn : EETimedBackgroundFrameIn;
    port eeTimedSwOtherZoneFwBgOut : EETimedBackgroundFrameOut;
    port eeTimedSwOtherZoneFwBackboneIdOut : EETimedNodeIdentityPacketOut;
  }

  part def EETimedOtherZoneClockSyncFirmware {
    doc /*
     * Carries eeTimedClockSynchronizer on the other zone controller above
     * EETimedEmbeddedRuntimeLayer and EETimedOtherZoneNetworkHAL (REQ-EE-011,
     * REQ-EE-018). In shaped or direct-route runs without link loss, a 300 ms
     * delay fault or clock-offset injection, it follows IEEE 802.1AS from the
     * Ethernet backbone. That holds local clock offset within 5 ms in
     * magnitude of wall-clock time. Its build and IEEE 802.1AS configuration
     * identity reports through the co-located background firmware at startup
     * (REQ-EE-023). Assigned to eeTimedOtherZoneController via
     * SoftwareToNodeAssignment. On the bench, a testbed process stands in for
     * it.
     */
    port eeTimedSwOtherZoneFwClockIn : EETimedEthernetClockSyncIn;
  }

  part def EETimedActuationControlFirmware {
    doc /*
     * Carries eeTimedActuationEnd on the actuation ECU above
     * EETimedEmbeddedRuntimeLayer, EETimedActuationNetworkHAL and
     * EETimedActuationOutputHAL. At startup before the first command, it sends
     * this node's combined EETimedNodeIdentityFrame on the active CAN FD route
     * (REQ-EE-023). That identity covers both actuation control and co-located
     * CanTSyn clock-sync software and configuration. For each incoming
     * EETimedCommandFrame, it reads local synchronized time from
     * EETimedActuationClockSyncFirmware. It checks CRC-32, sequence count and
     * issue-time age across [-5 ms, +100 ms] without computing any detection
     * part anew (REQ-EE-019 to REQ-EE-021). Valid commands update
     * EETimedSwActuatorMotionSetpoint at EETimedActuationOutputHAL immediately
     * while absence stays within 200 ms. It gives nothing before the first
     * valid command and ignores invalid frames. It tracks valid-command
     * absence on monotonic elapsed local time independent of synchronized
     * clock-offset steps. Once more than 200 ms of simulation time pass with
     * no valid command, it latches the 4 m/s² stop response by 300 ms
     * (REQ-EE-022). Assigned to eeTimedActuationECU via
     * SoftwareToNodeAssignment. On the bench, a testbed process stands in for
     * it.
     */
    port eeTimedSwActFwZoneCmdIn : EETimedCommandFrameIn;
    port eeTimedSwActFwDirectCmdIn : EETimedCommandFrameIn;
    port eeTimedSwActFwLocalClockIn : EETimedSwLocalClockReadingIn;
    port eeTimedSwActFwZoneIdOut : EETimedNodeIdentityFrameOut;
    port eeTimedSwActFwDirectIdOut : EETimedNodeIdentityFrameOut;
    port eeTimedSwActFwAppliedOut : EETimedSwActuatorSetpointOut;
  }

  part def EETimedActuationClockSyncFirmware {
    doc /*
     * Carries eeTimedClockSynchronizer on the actuation ECU above
     * EETimedEmbeddedRuntimeLayer and EETimedActuationNetworkHAL (REQ-EE-011,
     * REQ-EE-018). It follows CanTSyn Sync and Follow-Up frames on the active
     * CAN FD link. Local clock offset stays within 5 ms in magnitude of
     * wall-clock time. That holds in shaped or direct-route runs without link
     * loss, a 300 ms delay fault or clock-offset injection. It supplies
     * synchronized EETimedSwLocalClockReading values to
     * EETimedActuationControlFirmware for command age checking, including
     * under System 2 SC-EE-011 clock-offset injection. Its build and CanTSyn
     * configuration identity reports through the co-located actuation control
     * firmware at startup (REQ-EE-023). Assigned to eeTimedActuationECU via
     * SoftwareToNodeAssignment. On the bench, a testbed process stands in for
     * it.
     */
    port eeTimedSwActClkZoneIn : EETimedCanClockSyncIn;
    port eeTimedSwActClkDirectIn : EETimedCanClockSyncIn;
    port eeTimedSwActClockReadingOut : EETimedSwLocalClockReadingOut;
  }

  /* ─── Node software stacks across all four active compute nodes ─── */

  part def EETimedCentralSoftwareStack {
    doc /*
     * Software and execution layers on the central computer's network side
     * (imported compute node eeTimedCentralComputer, never redeclared here).
     * Runs on main-side OSPlatformLayer and EclipseSCORE of
     * DE4SDV_SDVPlatformStack above EETimedCentralNetworkHAL without touching
     * the guest or hypervisor side. Carries no logical element itself; its
     * four services carry the central logical roles.
     */
    port eeTimedSwCentralCmdIn : EETimedBoundaryCommandIn;
    port eeTimedSwCentralBgIn : EETimedBoundaryCompetingTrafficIn;
    port eeTimedSwCentralBackboneCmdOut : EETimedCommandPacketOut;
    port eeTimedSwCentralBackboneBgOut : EETimedBackgroundFrameOut;
    port eeTimedSwCentralBackboneClkOut : EETimedEthernetClockSyncOut;
    port eeTimedSwCentralDirectCmdOut : EETimedCommandFrameOut;
    port eeTimedSwCentralDirectClkOut : EETimedCanClockSyncOut;
    port eeTimedSwCentralBackboneIdIn : EETimedNodeIdentityPacketIn;
    port eeTimedSwCentralDirectIdIn : EETimedNodeIdentityFrameIn;
    ref part eeTimedSwCentralOS : OSPlatformLayer;
    ref part eeTimedSwCentralSCORE : EclipseSCORE;
    part eeTimedCentralNetworkHAL : EETimedCentralNetworkHAL;
    part eeTimedNetworkIdentityRecorderService : EETimedNetworkIdentityRecorderService;
    part eeTimedNetworkGatewayService : EETimedNetworkGatewayService;
    part eeTimedBackgroundTrafficService : EETimedBackgroundTrafficService;
    part eeTimedCentralClockSyncService : EETimedCentralClockSyncService;

    bind eeTimedSwCentralCmdIn = eeTimedNetworkGatewayService.eeTimedSwGwScoreCmdIn;
    bind eeTimedSwCentralBgIn = eeTimedBackgroundTrafficService.eeTimedSwBgBoundaryIn;
    bind eeTimedSwCentralBackboneCmdOut = eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneCmdTxOut;
    bind eeTimedSwCentralBackboneBgOut = eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneBgTxOut;
    bind eeTimedSwCentralBackboneClkOut = eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneClkTxOut;
    bind eeTimedSwCentralDirectCmdOut = eeTimedCentralNetworkHAL.eeTimedSwCentralHalDirectCmdTxOut;
    bind eeTimedSwCentralDirectClkOut = eeTimedCentralNetworkHAL.eeTimedSwCentralHalDirectClkTxOut;
    bind eeTimedSwCentralBackboneIdIn = eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneIdRxIn;
    bind eeTimedSwCentralDirectIdIn = eeTimedCentralNetworkHAL.eeTimedSwCentralHalDirectIdRxIn;

    connection eeTimedSwIdentityReadyGate
      connect eeTimedNetworkIdentityRecorderService.eeTimedSwRecReadyOut to eeTimedNetworkGatewayService.eeTimedSwGwReadyIn;
    connection eeTimedSwCentralLocalClockToGateway
      connect eeTimedCentralClockSyncService.eeTimedSwCentralClkLocalOut to eeTimedNetworkGatewayService.eeTimedSwGwLocalClockIn;
    connection eeTimedSwGwToBackboneHAL
      connect eeTimedNetworkGatewayService.eeTimedSwGwBackboneCmdOut to eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneCmdTxIn;
    connection eeTimedSwGwToDirectHAL
      connect eeTimedNetworkGatewayService.eeTimedSwGwDirectCmdOut to eeTimedCentralNetworkHAL.eeTimedSwCentralHalDirectCmdTxIn;
    connection eeTimedSwBgToBackboneHAL
      connect eeTimedBackgroundTrafficService.eeTimedSwBgBackboneOut to eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneBgTxIn;
    connection eeTimedSwClkToBackboneHAL
      connect eeTimedCentralClockSyncService.eeTimedSwCentralClkBackboneOut to eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneClkTxIn;
    connection eeTimedSwClkToDirectHAL
      connect eeTimedCentralClockSyncService.eeTimedSwCentralClkDirectOut to eeTimedCentralNetworkHAL.eeTimedSwCentralHalDirectClkTxIn;
    connection eeTimedSwBackboneIdFromHAL
      connect eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneIdRxOut to eeTimedNetworkIdentityRecorderService.eeTimedSwRecBackboneIdIn;
    connection eeTimedSwDirectIdFromHAL
      connect eeTimedCentralNetworkHAL.eeTimedSwCentralHalDirectIdRxOut to eeTimedNetworkIdentityRecorderService.eeTimedSwRecDirectIdIn;
  }

  part def EETimedActuationZoneSoftwareStack {
    doc /*
     * Software and execution layers on the actuation zone controller (imported
     * compute node eeTimedActuationZoneController, never redeclared here).
     * Runs gateway and clock-sync firmware on EETimedEmbeddedRuntimeLayer
     * above EETimedActuationZoneNetworkHAL. Carries no logical element itself.
     */
    port eeTimedSwActZoneBackboneCmdIn : EETimedCommandPacketIn;
    port eeTimedSwActZoneBusCmdOut : EETimedCommandFrameOut;
    port eeTimedSwActZoneBackboneClkIn : EETimedEthernetClockSyncIn;
    port eeTimedSwActZoneBusClkOut : EETimedCanClockSyncOut;
    port eeTimedSwActZoneBusIdIn : EETimedNodeIdentityFrameIn;
    port eeTimedSwActZoneBackboneIdOut : EETimedNodeIdentityPacketOut;
    part eeTimedSwActZoneRuntime : EETimedEmbeddedRuntimeLayer;
    part eeTimedActZoneNetworkHAL : EETimedActuationZoneNetworkHAL;
    part eeTimedActuationZoneGatewayFirmware : EETimedActuationZoneGatewayFirmware;
    part eeTimedActuationZoneClockSyncFirmware : EETimedActuationZoneClockSyncFirmware;

    bind eeTimedSwActZoneBackboneCmdIn = eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBackboneCmdRxIn;
    bind eeTimedSwActZoneBusCmdOut = eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBusCmdTxOut;
    bind eeTimedSwActZoneBackboneClkIn = eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBackboneClkRxIn;
    bind eeTimedSwActZoneBusClkOut = eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBusClkTxOut;
    bind eeTimedSwActZoneBusIdIn = eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBusIdRxIn;
    bind eeTimedSwActZoneBackboneIdOut = eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBackboneIdTxOut;

    connection eeTimedSwActZoneCmdFromHAL
      connect eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBackboneCmdRxOut to eeTimedActuationZoneGatewayFirmware.eeTimedSwActZoneFwCmdIn;
    connection eeTimedSwActZoneFrameToHAL
      connect eeTimedActuationZoneGatewayFirmware.eeTimedSwActZoneFwFrameOut to eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBusCmdTxIn;
    connection eeTimedSwActZoneClkFromHAL
      connect eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBackboneClkRxOut to eeTimedActuationZoneClockSyncFirmware.eeTimedSwActZoneFwClkIn;
    connection eeTimedSwActZoneCanClkToHAL
      connect eeTimedActuationZoneClockSyncFirmware.eeTimedSwActZoneFwCanClkOut to eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBusClkTxIn;
    connection eeTimedSwActZoneBusIdFromHAL
      connect eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBusIdRxOut to eeTimedActuationZoneGatewayFirmware.eeTimedSwActZoneFwBusIdIn;
    connection eeTimedSwActZoneBackboneIdToHAL
      connect eeTimedActuationZoneGatewayFirmware.eeTimedSwActZoneFwBackboneIdOut to eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBackboneIdTxIn;
  }

  part def EETimedOtherZoneSoftwareStack {
    doc /*
     * Software and execution layers on the other zone controller (imported
     * compute node eeTimedOtherZoneController, never redeclared here). Runs
     * background-traffic and clock-sync firmware on
     * EETimedEmbeddedRuntimeLayer above EETimedOtherZoneNetworkHAL. Carries
     * no logical element itself.
     */
    port eeTimedSwOtherZoneBackboneBgIn : EETimedBackgroundFrameIn;
    port eeTimedSwOtherZoneSinkBgOut : EETimedBackgroundFrameOut;
    port eeTimedSwOtherZoneBackboneClkIn : EETimedEthernetClockSyncIn;
    port eeTimedSwOtherZoneBackboneIdOut : EETimedNodeIdentityPacketOut;
    part eeTimedSwOtherZoneRuntime : EETimedEmbeddedRuntimeLayer;
    part eeTimedOtherZoneNetworkHAL : EETimedOtherZoneNetworkHAL;
    part eeTimedOtherZoneBackgroundFirmware : EETimedOtherZoneBackgroundFirmware;
    part eeTimedOtherZoneClockSyncFirmware : EETimedOtherZoneClockSyncFirmware;

    bind eeTimedSwOtherZoneBackboneBgIn = eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalBackboneBgRxIn;
    bind eeTimedSwOtherZoneSinkBgOut = eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalSinkBgTxOut;
    bind eeTimedSwOtherZoneBackboneClkIn = eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalBackboneClkRxIn;
    bind eeTimedSwOtherZoneBackboneIdOut = eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalBackboneIdTxOut;

    connection eeTimedSwOtherZoneBgFromHAL
      connect eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalBackboneBgRxOut to eeTimedOtherZoneBackgroundFirmware.eeTimedSwOtherZoneFwBgIn;
    connection eeTimedSwOtherZoneBgToHAL
      connect eeTimedOtherZoneBackgroundFirmware.eeTimedSwOtherZoneFwBgOut to eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalSinkBgTxIn;
    connection eeTimedSwOtherZoneClkFromHAL
      connect eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalBackboneClkRxOut to eeTimedOtherZoneClockSyncFirmware.eeTimedSwOtherZoneFwClockIn;
    connection eeTimedSwOtherZoneIdToHAL
      connect eeTimedOtherZoneBackgroundFirmware.eeTimedSwOtherZoneFwBackboneIdOut to eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalBackboneIdTxIn;
  }

  part def EETimedActuationSoftwareStack {
    doc /*
     * Software and execution layers on the actuation ECU (imported compute
     * node eeTimedActuationECU, never redeclared here). Runs actuation control
     * and clock-sync firmware on EETimedEmbeddedRuntimeLayer above
     * EETimedActuationNetworkHAL and EETimedActuationOutputHAL. Carries no
     * logical element itself.
     */
    port eeTimedSwActZoneCmdIn : EETimedCommandFrameIn;
    port eeTimedSwActDirectCmdIn : EETimedCommandFrameIn;
    port eeTimedSwActZoneClkIn : EETimedCanClockSyncIn;
    port eeTimedSwActDirectClkIn : EETimedCanClockSyncIn;
    port eeTimedSwActZoneIdOut : EETimedNodeIdentityFrameOut;
    port eeTimedSwActDirectIdOut : EETimedNodeIdentityFrameOut;
    port eeTimedSwActSetpointOut : EETimedSwActuatorSetpointOut;
    part eeTimedSwActRuntime : EETimedEmbeddedRuntimeLayer;
    part eeTimedActuationNetworkHAL : EETimedActuationNetworkHAL;
    part eeTimedActuationOutputHAL : EETimedActuationOutputHAL;
    part eeTimedActuationControlFirmware : EETimedActuationControlFirmware;
    part eeTimedActuationClockSyncFirmware : EETimedActuationClockSyncFirmware;

    bind eeTimedSwActZoneCmdIn = eeTimedActuationNetworkHAL.eeTimedSwActHalZoneCmdRxIn;
    bind eeTimedSwActDirectCmdIn = eeTimedActuationNetworkHAL.eeTimedSwActHalDirectCmdRxIn;
    bind eeTimedSwActZoneClkIn = eeTimedActuationNetworkHAL.eeTimedSwActHalZoneClkRxIn;
    bind eeTimedSwActDirectClkIn = eeTimedActuationNetworkHAL.eeTimedSwActHalDirectClkRxIn;
    bind eeTimedSwActZoneIdOut = eeTimedActuationNetworkHAL.eeTimedSwActHalZoneIdTxOut;
    bind eeTimedSwActDirectIdOut = eeTimedActuationNetworkHAL.eeTimedSwActHalDirectIdTxOut;
    bind eeTimedSwActSetpointOut = eeTimedActuationOutputHAL.eeTimedSwActOutHalOut;

    connection eeTimedSwActZoneCmdFromHAL
      connect eeTimedActuationNetworkHAL.eeTimedSwActHalZoneCmdRxOut to eeTimedActuationControlFirmware.eeTimedSwActFwZoneCmdIn;
    connection eeTimedSwActDirectCmdFromHAL
      connect eeTimedActuationNetworkHAL.eeTimedSwActHalDirectCmdRxOut to eeTimedActuationControlFirmware.eeTimedSwActFwDirectCmdIn;
    connection eeTimedSwActZoneClkFromHAL
      connect eeTimedActuationNetworkHAL.eeTimedSwActHalZoneClkRxOut to eeTimedActuationClockSyncFirmware.eeTimedSwActClkZoneIn;
    connection eeTimedSwActDirectClkFromHAL
      connect eeTimedActuationNetworkHAL.eeTimedSwActHalDirectClkRxOut to eeTimedActuationClockSyncFirmware.eeTimedSwActClkDirectIn;
    connection eeTimedSwActLocalClockToControl
      connect eeTimedActuationClockSyncFirmware.eeTimedSwActClockReadingOut to eeTimedActuationControlFirmware.eeTimedSwActFwLocalClockIn;
    connection eeTimedSwActAppliedToOutputHAL
      connect eeTimedActuationControlFirmware.eeTimedSwActFwAppliedOut to eeTimedActuationOutputHAL.eeTimedSwActOutHalIn;
    connection eeTimedSwActZoneIdToHAL
      connect eeTimedActuationControlFirmware.eeTimedSwActFwZoneIdOut to eeTimedActuationNetworkHAL.eeTimedSwActHalZoneIdTxIn;
    connection eeTimedSwActDirectIdToHAL
      connect eeTimedActuationControlFirmware.eeTimedSwActFwDirectIdOut to eeTimedActuationNetworkHAL.eeTimedSwActHalDirectIdTxIn;
  }

  /* ─── Context realizations outside the timed vehicle network boundary ─── */

  part def EETimedScoreCommandContext {
    doc /*
     * Context stand-in for the Eclipse S-CORE command source outside the timed
     * vehicle network boundary on the central computer. It publishes each
     * DrivingCommandEventPayload to EETimedNetworkGatewayService
     * (REQ-EE-012). Carries no logical element and receives no logical
     * allocation. On the bench, a testbed source stands in for it.
     */
    port eeTimedSwScoreSourceOut : DrivingCommandEventOut;
  }

  part def EETimedBackgroundSourceContext {
    doc /*
     * Context stand-in for external non-safety vehicle-domain applications
     * generating competing background Ethernet traffic outside the timed
     * vehicle network boundary (REQ-EE-015). Carries no logical element and
     * receives no logical allocation. On the bench, a traffic generator stands
     * in for it.
     */
    port eeTimedSwBgSourceOut : EETimedBackgroundFrameOut;
  }

  part def EETimedSmartVehicleActuatorsContext {
    doc /*
     * Context stand-in for smart low-level steering, drive and brake actuators
     * outside the timed vehicle network boundary. It consumes motion
     * set-points from EETimedActuationOutputHAL and sends nothing back
     * (eeTimingSensorFeedbackOutOfScope). Carries no logical element and
     * receives no logical allocation. On the bench, a testbed vehicle sink
     * stands in for it.
     */
    port eeTimedSwActuatorTargetIn : EETimedSwActuatorSetpointIn;
  }

  part def EETimedNonActuationSinkContext {
    doc /*
     * Context stand-in for the external non-actuation destination outside the
     * timed vehicle network boundary (REQ-EE-013, REQ-EE-015). It consumes
     * competing background Ethernet frames from
     * EETimedOtherZoneBackgroundFirmware and sends nothing back. Carries no
     * logical element and receives no logical allocation. On the bench, a
     * testbed background sink stands in for it.
     */
    port eeTimedSwNonActuationSinkIn : EETimedBackgroundFrameIn;
  }

  /* ─── The timed vehicle network physical software system ─── */

  #PhysicalSoftwareRealization part def EETimedVehicleNetworkSoftwareSystem :> EETimedVehicleNetworkSystem {
    doc /*
     * Physical software realization of the timed zonal vehicle network,
     * specializing EETimedVehicleNetworkSystem. It contains four node software
     * stacks covering all four active compute nodes: central computer network
     * side, actuation zone controller, other zone controller and actuation
     * ECU. Each stack holds execution layers, local node-level HALs and
     * software elements, totaling ten software elements. Four System 1
     * external contexts sit outside the boundary: S-CORE command source,
     * background-traffic source, smart low-level actuators and non-actuation
     * sink. The four compute nodes stay declared once in
     * DE4SDV_EENetworkTimingPhysicalEERealization and bind to their software
     * elements via SoftwareToNodeAssignment allocations. No part here stands
     * for an element of the bench.
     */
    ref part eeTimedScoreCommandContext : EETimedScoreCommandContext;
    ref part eeTimedBackgroundSourceContext : EETimedBackgroundSourceContext;
    part eeTimedCentralSoftware : EETimedCentralSoftwareStack;
    part eeTimedActuationZoneSoftware : EETimedActuationZoneSoftwareStack;
    part eeTimedOtherZoneSoftware : EETimedOtherZoneSoftwareStack;
    part eeTimedActuationSoftware : EETimedActuationSoftwareStack;
    ref part eeTimedSmartVehicleActuatorsContext : EETimedSmartVehicleActuatorsContext;
    ref part eeTimedNonActuationSinkContext : EETimedNonActuationSinkContext;

    // Boundary ingress from S-CORE path and external competing-load applications.
    connection eeTimedSwScoreEventToCentral
      connect eeTimedScoreCommandContext.eeTimedSwScoreSourceOut to eeTimedCentralSoftware.eeTimedSwCentralCmdIn;
    connection eeTimedSwCompetingBgToCentral
      connect eeTimedBackgroundSourceContext.eeTimedSwBgSourceOut to eeTimedCentralSoftware.eeTimedSwCentralBgIn;

    // Downlink driving-command exchanges across node HALs.
    connection eeTimedSwBackboneCmdExchange
      connect eeTimedCentralSoftware.eeTimedSwCentralBackboneCmdOut to eeTimedActuationZoneSoftware.eeTimedSwActZoneBackboneCmdIn;
    connection eeTimedSwZoneBusCmdExchange
      connect eeTimedActuationZoneSoftware.eeTimedSwActZoneBusCmdOut to eeTimedActuationSoftware.eeTimedSwActZoneCmdIn;
    connection eeTimedSwDirectLinkCmdExchange
      connect eeTimedCentralSoftware.eeTimedSwCentralDirectCmdOut to eeTimedActuationSoftware.eeTimedSwActDirectCmdIn;

    // Isolated competing background Ethernet exchanges across node HALs.
    connection eeTimedSwBackboneBgExchange
      connect eeTimedCentralSoftware.eeTimedSwCentralBackboneBgOut to eeTimedOtherZoneSoftware.eeTimedSwOtherZoneBackboneBgIn;
    connection eeTimedSwBgToNonActuationSink
      connect eeTimedOtherZoneSoftware.eeTimedSwOtherZoneSinkBgOut to eeTimedNonActuationSinkContext.eeTimedSwNonActuationSinkIn;

    // Node clock-synchronization exchanges across all four compute nodes (IEEE 802.1AS and CanTSyn).
    connection eeTimedSwBackboneClkToActZone
      connect eeTimedCentralSoftware.eeTimedSwCentralBackboneClkOut to eeTimedActuationZoneSoftware.eeTimedSwActZoneBackboneClkIn;
    connection eeTimedSwBackboneClkToOtherZone
      connect eeTimedCentralSoftware.eeTimedSwCentralBackboneClkOut to eeTimedOtherZoneSoftware.eeTimedSwOtherZoneBackboneClkIn;
    connection eeTimedSwZoneBusClkToActECU
      connect eeTimedActuationZoneSoftware.eeTimedSwActZoneBusClkOut to eeTimedActuationSoftware.eeTimedSwActZoneClkIn;
    connection eeTimedSwDirectLinkClkToActECU
      connect eeTimedCentralSoftware.eeTimedSwCentralDirectClkOut to eeTimedActuationSoftware.eeTimedSwActDirectClkIn;

    // Startup identity readback across all three remote compute nodes before the first command (REQ-EE-023).
    connection eeTimedSwZoneBusIdReadback
      connect eeTimedActuationSoftware.eeTimedSwActZoneIdOut to eeTimedActuationZoneSoftware.eeTimedSwActZoneBusIdIn;
    connection eeTimedSwBackboneActZoneIdReadback
      connect eeTimedActuationZoneSoftware.eeTimedSwActZoneBackboneIdOut to eeTimedCentralSoftware.eeTimedSwCentralBackboneIdIn;
    connection eeTimedSwBackboneOtherZoneIdReadback
      connect eeTimedOtherZoneSoftware.eeTimedSwOtherZoneBackboneIdOut to eeTimedCentralSoftware.eeTimedSwCentralBackboneIdIn;
    connection eeTimedSwDirectLinkIdReadback
      connect eeTimedActuationSoftware.eeTimedSwActDirectIdOut to eeTimedCentralSoftware.eeTimedSwCentralDirectIdIn;

    // Actuator output HAL hand-off to smart low-level vehicle actuators.
    connection eeTimedSwActuatorSetpointToVehicle
      connect eeTimedActuationSoftware.eeTimedSwActSetpointOut to eeTimedSmartVehicleActuatorsContext.eeTimedSwActuatorTargetIn;
  }

  part eeTimedVehicleNetworkSoftwareSystem : EETimedVehicleNetworkSoftwareSystem {
    doc /*
     * Software realization of the timed vehicle network as the Phase 8 views
     * draw it: the single usage of EETimedVehicleNetworkSoftwareSystem. It
     * depicts the software realization of timedVehicleNetwork and binds to
     * nothing.
     */
  }

  /* ─── Logical-to-software allocations (allocatedTo) ─── */

  allocation eeTimedSwRecorderToIdentityService
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedIdentityRecorder
    to eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkIdentityRecorderService;
  allocation eeTimedSwCmdCarrierToGatewayService
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier
    to eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkGatewayService;
  allocation eeTimedSwBgCarrierToBackgroundService
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier
    to eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedBackgroundTrafficService;
  allocation eeTimedSwClockSyncToCentralService
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralClockSyncService;
  allocation eeTimedSwCmdCarrierToActZoneFirmware
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier
    to eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneGatewayFirmware;
  allocation eeTimedSwClockSyncToActZoneFirmware
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneClockSyncFirmware;
  allocation eeTimedSwBgCarrierToOtherZoneFirmware
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier
    to eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneBackgroundFirmware;
  allocation eeTimedSwClockSyncToOtherZoneFirmware
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneClockSyncFirmware;
  allocation eeTimedSwActuationEndToControlFirmware
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedActuationEnd
    to eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationControlFirmware;
  allocation eeTimedSwClockSyncToActClockFirmware
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationClockSyncFirmware;

  /* ─── Software-to-compute-node assignments across all four compute nodes ─── */

  allocation eeTimedAssignIdentityServiceToCentral : SoftwareToNodeAssignment
    allocate eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkIdentityRecorderService
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer;
  allocation eeTimedAssignGatewayServiceToCentral : SoftwareToNodeAssignment
    allocate eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkGatewayService
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer;
  allocation eeTimedAssignBackgroundServiceToCentral : SoftwareToNodeAssignment
    allocate eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedBackgroundTrafficService
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer;
  allocation eeTimedAssignClockSyncServiceToCentral : SoftwareToNodeAssignment
    allocate eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralClockSyncService
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedCentralComputer;
  allocation eeTimedAssignActZoneGatewayToActZone : SoftwareToNodeAssignment
    allocate eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneGatewayFirmware
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneController;
  allocation eeTimedAssignActZoneClockSyncToActZone : SoftwareToNodeAssignment
    allocate eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneClockSyncFirmware
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationZoneController;
  allocation eeTimedAssignOtherZoneBgToOtherZone : SoftwareToNodeAssignment
    allocate eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneBackgroundFirmware
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneController;
  allocation eeTimedAssignOtherZoneClockSyncToOtherZone : SoftwareToNodeAssignment
    allocate eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneClockSyncFirmware
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedOtherZoneController;
  allocation eeTimedAssignActControlToActECU : SoftwareToNodeAssignment
    allocate eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationControlFirmware
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU;
  allocation eeTimedAssignActClockSyncToActECU : SoftwareToNodeAssignment
    allocate eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationClockSyncFirmware
    to eeTimedVehicleNetworkPhysicalSystem::eeTimedActuationECU;

  /* ─── System-to-software signal mappings covering all ten software elements ─── */

  allocation eeTimedSwScoreBoundaryMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier
    to eeTimedVehicleNetworkSoftwareSystem.eeTimedCentralSoftware.eeTimedNetworkGatewayService.eeTimedSwGwScoreCmdIn {
    item <'MAP-EE-TIMED-SW-SCORE-BOUNDARY'> eeTimedSwScoreBoundaryMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Driving-command mw::com event entering EETimedNetworkGatewayService
       * from the Eclipse S-CORE path on the central computer (REQ-EE-012,
       * REQ-EE-020).
       */
      attribute :>> semanticSource = "driving command from Eclipse S-CORE entering EETimedNetworkGatewayService, typed by DrivingCommandEventPayload with DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; issueTime, sequenceCount and checkValue are protocol fields, no vehicle signal";
      attribute :>> softwareContractArtifact = "Eclipse S-CORE mw::com subscription contract of EETimedNetworkGatewayService on the central computer, candidate";
      attribute :>> softwareContractMessage = "DrivingCommandEventPayload, one mw::com event per driving command, candidate";
      attribute :>> softwareContractField = "steeringAngle, acceleration, issueTime, sequenceCount, checkValue, exact";
      attribute :>> dataTypeAndUnit = "steeringAngle in degrees (positive left); acceleration in m/s² (negative decelerate); issueTime in seconds on vehicle shared time base (simulation time on the bench); sequenceCount uint32 from 1; checkValue CRC-32";
      attribute :>> timingQualityAndState = "active only after EETimedNetworkIdentityRecorderService releases EETimedSwIdentityReady; reads synchronized take time from EETimedCentralClockSyncService for REQ-EE-016 (on the bench, host wall-clock and simulation time stand in at 1:1)";
      attribute :>> transformationRule = "none: copies all five parts into EETimedCommandFrame unchanged and computes no detection part anew (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EETimedNetworkGatewayService mw::com subscription and verify REQ-EE-012 and REQ-EE-016 in phase 10; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedSwImplementationOpen";
    }
  }

  allocation eeTimedSwCentralHalTxMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier
    to eeTimedVehicleNetworkSoftwareSystem.eeTimedCentralSoftware.eeTimedNetworkGatewayService {
    item <'MAP-EE-TIMED-SW-CENTRAL-HAL-TX'> eeTimedSwCentralHalTxMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Outbound command hand-off from EETimedNetworkGatewayService across
       * EETimedCentralNetworkHAL onto the Ethernet backbone or direct CAN FD
       * link.
       */
      attribute :>> semanticSource = "EETimedCommandPacket (high-priority IEEE 802.1Q VLAN PCP) or EETimedCommandFrame carrying DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; encapsulation, VLAN PCP and detection parts are protocol fields, no vehicle signal";
      attribute :>> softwareContractArtifact = "EETimedCentralNetworkHAL transmit interface (IEEE 1722 with VLAN PCP high-priority socket TX and SocketCAN CAN FD TX), candidate";
      attribute :>> softwareContractMessage = "EETimedCommandPacket on the zone route or EETimedCommandFrame on the direct route, candidate";
      attribute :>> softwareContractField = "eeTimedCarriedFrame (eeTimedSteeringAngleSignal, eeTimedAccelerationSignal, issueTime, sequenceCount, checkValue), exact";
      attribute :>> dataTypeAndUnit = "24-byte CAN FD payload bytes plus IEEE 1722 and VLAN PCP headers; signal units as at boundary";
      attribute :>> timingQualityAndState = "one transmission per taken command on the configured route with high-priority strict queuing on Ethernet egress (REQ-EE-016, REQ-EE-017)";
      attribute :>> transformationRule = "route setting selects one outbound HAL channel per run (REQ-EE-013); command frame bytes leave unchanged (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EETimedCentralNetworkHAL high-priority transmit path and verify REQ-EE-014, REQ-EE-016, REQ-EE-017 and REQ-EE-020 in phase 10; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedSwImplementationOpen";
    }
  }

  allocation eeTimedSwCentralBgHalMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier
    to eeTimedVehicleNetworkSoftwareSystem.eeTimedCentralSoftware.eeTimedBackgroundTrafficService {
    item <'MAP-EE-TIMED-SW-CENTRAL-BG-HAL'> eeTimedSwCentralBgHalMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Competing background Ethernet frames handed from
       * EETimedBackgroundTrafficService across EETimedCentralNetworkHAL in the
       * lower-priority VLAN PCP class (REQ-EE-013, REQ-EE-015).
       */
      attribute :>> semanticSource = "EETimedBackgroundEthernetFrame taken from external vehicle-domain applications and sent to EETimedCentralNetworkHAL in lower-priority IEEE 802.1Q VLAN PCP class: competing load traffic, no vehicle signal";
      attribute :>> softwareContractArtifact = "EETimedCentralNetworkHAL lower-priority best-effort Ethernet transmit interface and traffic-class configuration, candidate";
      attribute :>> softwareContractMessage = "EETimedBackgroundEthernetFrame carrying bulk-burst and steady non-safety background flows, candidate";
      attribute :>> softwareContractField = "Ethernet frame payload, lower-priority VLAN PCP class and non-actuation destination address, candidate";
      attribute :>> dataTypeAndUnit = "natural byte counts and IEEE 802.1Q VLAN PCP class index, no vehicle signal unit";
      attribute :>> timingQualityAndState = "concurrent with driving commands on the Ethernet backbone in lower-priority class so background traffic never starves command packets";
      attribute :>> transformationRule = "tags competing frames in lower-priority best-effort class and confines destination away from actuation elements (REQ-EE-013, REQ-EE-015)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EETimedBackgroundTrafficService and verify REQ-EE-013 and REQ-EE-015 under SC-EE-008 and SC-EE-010; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedSwImplementationOpen";
    }
  }

  allocation eeTimedSwCentralClockMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkSoftwareSystem.eeTimedCentralSoftware.eeTimedCentralClockSyncService {
    item <'MAP-EE-TIMED-SW-CENTRAL-CLOCK'> eeTimedSwCentralClockMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Central clock-synchronization master transmissions and local clock
       * readback from EETimedCentralClockSyncService (REQ-EE-011, REQ-EE-018).
       */
      attribute :>> semanticSource = "IEEE 802.1AS Ethernet Grandmaster packets, direct CAN FD CanTSyn Time Master frames and local EETimedSwLocalClockReading to EETimedNetworkGatewayService: protocol time-sync metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EETimedCentralNetworkHAL IEEE 802.1AS high-priority TX, direct CAN FD CanTSyn TX, and local clock-read interface of EETimedCentralClockSyncService, candidate";
      attribute :>> softwareContractMessage = "EETimedEthernetClockSyncPacket, EETimedCanClockSyncFrame and EETimedSwLocalClockReading, candidate";
      attribute :>> softwareContractField = "sync domain, sequence counter, precise origin timestamp and local synchronized timestamp, candidate";
      attribute :>> dataTypeAndUnit = "timestamps in seconds on the vehicle shared time base (simulation time on the bench), no vehicle signal unit";
      attribute :>> timingQualityAndState = "periodic sync and follow-up transmission in high-priority VLAN PCP class and on direct CAN FD link; anchors all remote node clocks within 5 ms in magnitude of wall-clock time in shaped or direct-route runs without link loss, a 300 ms delay fault or clock-offset injection (REQ-EE-018)";
      attribute :>> transformationRule = "publishes central master time without adding clock offset; supplies synchronized take time to gateway service";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EETimedCentralClockSyncService and verify REQ-EE-018 in phase 10; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedSwImplementationOpen";
    }
  }

  allocation eeTimedSwIdentityReadbackMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedIdentityRecorder
    to eeTimedVehicleNetworkSoftwareSystem.eeTimedCentralSoftware.eeTimedNetworkIdentityRecorderService.eeTimedSwRecReadyOut {
    item <'MAP-EE-TIMED-SW-IDENTITY-READBACK'> eeTimedSwIdentityReadbackMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Pre-run startup identity collection across all three remote compute
       * nodes, record flushing and readiness gating by
       * EETimedNetworkIdentityRecorderService (REQ-EE-023).
       */
      attribute :>> semanticSource = "startup identity reports collected across EETimedCentralNetworkHAL from all three remote compute nodes, timed network identity record file and EETimedSwIdentityReady local gate: configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EETimedNetworkIdentityRecorderService readback collector, run identity file writer and local readiness gate to EETimedNetworkGatewayService, candidate";
      attribute :>> softwareContractMessage = "EETimedNodeIdentityPacket (backbone), EETimedNodeIdentityFrame (direct link), timed network identity record file and EETimedSwIdentityReady, candidate";
      attribute :>> softwareContractField = "route, topology, build commit, source diff digest, configuration file SHA-256 digests including shaping and clock configs, external runtime settings and ready latch, exact";
      attribute :>> dataTypeAndUnit = "strings, hexadecimal SHA-256 digests and one boolean readiness event; no vehicle signal unit";
      attribute :>> timingQualityAndState = "once per run at startup, completing before EETimedNetworkGatewayService takes the first driving command";
      attribute :>> transformationRule = "merges central, actuation zone controller, other zone controller and actuation ECU identity records unchanged and releases EETimedSwIdentityReady once flushed";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EETimedNetworkIdentityRecorderService and verify REQ-EE-023 across paired SC-EE-008 and SC-EE-010 runs; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole and gapEETimedSwImplementationOpen";
    }
  }

  allocation eeTimedSwActZoneGatewayHalMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier
    to eeTimedVehicleNetworkSoftwareSystem.eeTimedActuationZoneSoftware.eeTimedActuationZoneGatewayFirmware.eeTimedSwActZoneFwFrameOut {
    item <'MAP-EE-TIMED-SW-ACT-ZONE-GATEWAY-HAL'> eeTimedSwActZoneGatewayHalMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * EETimedActuationZoneGatewayFirmware unpacks each command packet onto
       * the zone CAN FD bus unchanged across EETimedActuationZoneNetworkHAL
       * and emits startup identity packets (REQ-EE-014, REQ-EE-020,
       * REQ-EE-023).
       */
      attribute :>> semanticSource = "EETimedCommandFrame unpacked unchanged across EETimedActuationZoneNetworkHAL carrying DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; detection parts and startup identity packets are protocol or configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EETimedActuationZoneNetworkHAL Ethernet RX/TX and zone CAN FD TX/RX driver interface and zone routing configuration, candidate";
      attribute :>> softwareContractMessage = "EETimedCommandFrame (downlink command) and high-priority VLAN PCP EETimedNodeIdentityPacket (startup readback covering actuation zone gateway, co-located clock-sync firmware and, on the zone route, actuation ECU), candidate";
      attribute :>> softwareContractField = "unpacked 24-byte EETimedCommandFrame unchanged; eeTimedCarriedIdentityFrame covering node gateway, clock-sync and zone-route actuation ECU identity at startup, exact";
      attribute :>> dataTypeAndUnit = "CAN FD payload bytes as built by the central computer; startup metadata carries no vehicle signal unit";
      attribute :>> timingQualityAndState = "one frame sent per received command packet with no command clock read; startup identity sent once before the first command";
      attribute :>> transformationRule = "strips only IEEE 1722 and VLAN PCP headers and repacks no command field or CRC-32 (REQ-EE-020)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EETimedActuationZoneGatewayFirmware and verify REQ-EE-014, REQ-EE-016, REQ-EE-020 and REQ-EE-023; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole, gapEETimedSwRuntimeNotSelected and gapEETimedSwImplementationOpen";
    }
  }

  allocation eeTimedSwActZoneClockMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkSoftwareSystem.eeTimedActuationZoneSoftware.eeTimedActuationZoneClockSyncFirmware {
    item <'MAP-EE-TIMED-SW-ACT-ZONE-CLOCK'> eeTimedSwActZoneClockMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * IEEE 802.1AS follower and zone CAN FD CanTSyn Time Master contract on
       * EETimedActuationZoneClockSyncFirmware (REQ-EE-011, REQ-EE-018).
       */
      attribute :>> semanticSource = "IEEE 802.1AS packets received from the Ethernet backbone and CanTSyn Sync/Follow-Up frames sent onto the actuation zone CAN FD bus across EETimedActuationZoneNetworkHAL: protocol time-sync metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EETimedActuationZoneNetworkHAL IEEE 802.1AS RX and zone CAN FD CanTSyn TX driver interface and clock-sync configuration, candidate";
      attribute :>> softwareContractMessage = "EETimedEthernetClockSyncPacket (inbound) and EETimedCanClockSyncFrame (outbound), candidate";
      attribute :>> softwareContractField = "gPTP sync timestamp and CanTSyn Sync/Follow-Up sequence counter and time base, candidate";
      attribute :>> dataTypeAndUnit = "timestamps in seconds on the vehicle shared time base (simulation time on the bench), no vehicle signal unit";
      attribute :>> timingQualityAndState = "holds actuation zone controller local clock offset within 5 ms in magnitude of wall-clock time in shaped or direct-route runs without link loss, a 300 ms delay fault or clock-offset injection (REQ-EE-018) and transmits periodic CanTSyn frames to the actuation ECU";
      attribute :>> transformationRule = "disciplines local node clock from IEEE 802.1AS without clock-offset injection and translates disciplined time into zone CanTSyn frames";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EETimedActuationZoneClockSyncFirmware and verify REQ-EE-018 in phase 10; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole, gapEETimedSwRuntimeNotSelected and gapEETimedSwImplementationOpen";
    }
  }

  allocation eeTimedSwOtherZoneBgHalMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier
    to eeTimedVehicleNetworkSoftwareSystem.eeTimedOtherZoneSoftware.eeTimedOtherZoneBackgroundFirmware.eeTimedSwOtherZoneFwBgOut {
    item <'MAP-EE-TIMED-SW-OTHER-ZONE-BG-HAL'> eeTimedSwOtherZoneBgHalMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Competing background Ethernet egress to the non-actuation sink and
       * pre-run startup identity emission on
       * EETimedOtherZoneBackgroundFirmware (REQ-EE-013, REQ-EE-015,
       * REQ-EE-023).
       */
      attribute :>> semanticSource = "lower-priority EETimedBackgroundEthernetFrame handed to the non-actuation sink and high-priority EETimedNodeIdentityPacket sent at startup across EETimedOtherZoneNetworkHAL: non-safety load and configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EETimedOtherZoneNetworkHAL Ethernet background RX/TX and startup identity TX driver interface, candidate";
      attribute :>> softwareContractMessage = "EETimedBackgroundEthernetFrame (to non-actuation sink) and EETimedNodeIdentityPacket (startup readback covering other zone background and co-located clock-sync firmware), candidate";
      attribute :>> softwareContractField = "background Ethernet payload bytes and startup eeTimedCarriedIdentityFrame covering node background and clock-sync identity, candidate";
      attribute :>> dataTypeAndUnit = "natural byte counts and hexadecimal SHA-256 digests, no vehicle signal unit";
      attribute :>> timingQualityAndState = "hands received background Ethernet frames to the non-actuation sink supporting at least 80% of offered background bytes in every run without Ethernet backbone link loss (REQ-EE-015), without entering actuation paths; sends startup identity once before the first command";
      attribute :>> transformationRule = "passes competing background Ethernet frames solely to the non-actuation sink and exposes zero CAN FD or driving-command path (REQ-EE-013)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EETimedOtherZoneBackgroundFirmware and verify REQ-EE-013, REQ-EE-015 and REQ-EE-023; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole, gapEETimedSwRuntimeNotSelected and gapEETimedSwImplementationOpen";
    }
  }

  allocation eeTimedSwOtherZoneClockMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkSoftwareSystem.eeTimedOtherZoneSoftware.eeTimedOtherZoneClockSyncFirmware.eeTimedSwOtherZoneFwClockIn {
    item <'MAP-EE-TIMED-SW-OTHER-ZONE-CLOCK'> eeTimedSwOtherZoneClockMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * IEEE 802.1AS follower contract on EETimedOtherZoneClockSyncFirmware
       * across EETimedOtherZoneNetworkHAL (REQ-EE-011, REQ-EE-018).
       */
      attribute :>> semanticSource = "IEEE 802.1AS packets received from the Ethernet backbone across EETimedOtherZoneNetworkHAL: protocol time-sync metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EETimedOtherZoneNetworkHAL IEEE 802.1AS RX driver interface and clock-sync configuration, candidate";
      attribute :>> softwareContractMessage = "EETimedEthernetClockSyncPacket (inbound), candidate";
      attribute :>> softwareContractField = "gPTP domain, sequence counter and precise origin timestamp, candidate";
      attribute :>> dataTypeAndUnit = "timestamps in seconds on the vehicle shared time base (simulation time on the bench), no vehicle signal unit";
      attribute :>> timingQualityAndState = "holds other zone controller local clock offset within 5 ms in magnitude of wall-clock time in shaped or direct-route runs without link loss, a 300 ms delay fault or clock-offset injection (REQ-EE-018)";
      attribute :>> transformationRule = "disciplines local node clock from IEEE 802.1AS without clock-offset injection";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EETimedOtherZoneClockSyncFirmware and verify REQ-EE-018 in phase 10; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole, gapEETimedSwRuntimeNotSelected and gapEETimedSwImplementationOpen";
    }
  }

  allocation eeTimedSwActuationInputHalMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedActuationEnd
    to eeTimedVehicleNetworkSoftwareSystem.eeTimedActuationSoftware.eeTimedActuationControlFirmware {
    item <'MAP-EE-TIMED-SW-ACTUATION-INPUT-HAL'> eeTimedSwActuationInputHalMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Incoming CAN FD command frames, local synchronized clock check,
       * monotonic elapsed-time absence tracking and startup identity emission
       * on EETimedActuationControlFirmware (REQ-EE-019 to REQ-EE-023).
       */
      attribute :>> semanticSource = "EETimedCommandFrame arriving across EETimedActuationNetworkHAL with DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; detection parts, EETimedSwLocalClockReading, monotonic timer and startup EETimedNodeIdentityFrame are protocol or configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EETimedActuationNetworkHAL dual-channel CAN FD RX/TX, local monotonic timer and synchronized clock interface, candidate";
      attribute :>> softwareContractMessage = "EETimedCommandFrame (inbound), EETimedSwLocalClockReading (local) and EETimedNodeIdentityFrame (startup outbound covering actuation control and co-located CanTSyn clock-sync firmware), candidate";
      attribute :>> softwareContractField = "steeringAngle, acceleration, issueTime, sequenceCount, checkValue, synchronized arrival timestamp, monotonic elapsed time and node startup identity covering control and CanTSyn software, exact";
      attribute :>> dataTypeAndUnit = "steeringAngle in degrees; acceleration in m/s²; issueTime and arrival time in seconds on node clock; elapsed absence in monotonic seconds; sequenceCount uint32; checkValue CRC-32";
      attribute :>> timingQualityAndState = "checks command age across [-5 ms, +100 ms] against local synchronized clock; latches stop response once monotonic absence exceeds 200 ms (onset <= 300 ms)";
      attribute :>> transformationRule = "checks received CRC-32 over the other received parts without computing any detection part anew (REQ-EE-020), checks sequenceCount == referenceCount + 1 and age in [-5 ms, +100 ms], discards invalid frames and keeps monotonic absence independent of clock-offset steps";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EETimedActuationControlFirmware validation and monotonic stop-response state machine and verify REQ-EE-019 to REQ-EE-023; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedSwRuntimeNotSelected and gapEETimedSwImplementationOpen";
    }
  }

  allocation eeTimedSwActuationOutputHalMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedActuationEnd
    to eeTimedVehicleNetworkSoftwareSystem.eeTimedActuationSoftware.eeTimedActuationControlFirmware.eeTimedSwActFwAppliedOut {
    item <'MAP-EE-TIMED-SW-ACTUATION-OUTPUT-HAL'> eeTimedSwActuationOutputHalMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Applied motion set-points handed from EETimedActuationControlFirmware
       * across EETimedActuationOutputHAL to smart low-level vehicle actuators
       * (REQ-EE-019, REQ-EE-021, REQ-EE-022).
       */
      attribute :>> semanticSource = "applied motion set-points typed by EETimedSwActuatorMotionSetpoint with DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration (or 4 m/s² stop response)";
      attribute :>> softwareContractArtifact = "EETimedActuationOutputHAL actuator motion set-point interface consumed by smart low-level steering, drive and brake actuators, candidate";
      attribute :>> softwareContractMessage = "EETimedSwActuatorMotionSetpoint, one update per valid command or latched stop response, candidate";
      attribute :>> softwareContractField = "eeTimedSwSteeringAngleSignal, eeTimedSwAccelerationSignal (alongside inherited steeringAngle and acceleration), exact";
      attribute :>> dataTypeAndUnit = "eeTimedSwSteeringAngleSignal in degrees (positive left); eeTimedSwAccelerationSignal in m/s² (negative decelerate)";
      attribute :>> timingQualityAndState = "updated immediately upon valid command arrival while absence <= 200 ms; nothing before first valid command; latched stop response (4 m/s² deceleration, held steering or 0°) from > 200 ms and <= 300 ms until run end";
      attribute :>> transformationRule = "direct motion set-point hand-off needing no vehicle speed input inside INC-EE-002 (eeTimingSensorFeedbackOutOfScope)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EETimedActuationOutputHAL binding to the testbed vehicle sink and verify REQ-EE-019, REQ-EE-021 and REQ-EE-022; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedSwRuntimeNotSelected and gapEETimedSwImplementationOpen";
    }
  }

  allocation eeTimedSwActuationClockMapping : SystemToSoftwareSignalMappingCandidate
    allocate EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer
    to eeTimedVehicleNetworkSoftwareSystem.eeTimedActuationSoftware.eeTimedActuationClockSyncFirmware.eeTimedSwActClockReadingOut {
    item <'MAP-EE-TIMED-SW-ACTUATION-CLOCK'> eeTimedSwActuationClockMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * CanTSyn follower and local synchronized clock supply on
       * EETimedActuationClockSyncFirmware (REQ-EE-018, REQ-EE-019).
       */
      attribute :>> semanticSource = "CanTSyn Sync/Follow-Up frames received across EETimedActuationNetworkHAL and local EETimedSwLocalClockReading handed to EETimedActuationControlFirmware: protocol time-sync metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "EETimedActuationNetworkHAL CanTSyn RX driver interface and local synchronized clock provider to EETimedActuationControlFirmware, candidate";
      attribute :>> softwareContractMessage = "EETimedCanClockSyncFrame (inbound) and EETimedSwLocalClockReading (local outbound), candidate";
      attribute :>> softwareContractField = "CanTSyn sequence counter, time-master timestamp and local synchronized node clock reading, candidate";
      attribute :>> dataTypeAndUnit = "timestamps in seconds on the vehicle shared time base (simulation time on the bench), no vehicle signal unit";
      attribute :>> timingQualityAndState = "holds actuation ECU local clock offset within 5 ms in magnitude of wall-clock time in shaped or direct-route runs without link loss, a 300 ms delay fault or clock-offset injection (REQ-EE-018); reflects System 2 SC-EE-011 +150 ms or -150 ms clock-offset disturbances without altering monotonic absence timers";
      attribute :>> transformationRule = "disciplines local synchronized clock to active CAN FD CanTSyn Time Master and exposes synchronized readings to EETimedActuationControlFirmware";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EETimedActuationClockSyncFirmware and verify REQ-EE-018 and SC-EE-011 in phase 10; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEETimedConfigurationNamedByRole, gapEETimedSwRuntimeNotSelected and gapEETimedSwImplementationOpen";
    }
  }

  /* ─── What this software realization defines on framing and E/E records ─── */

  comment eeTimedPhase8SwNodeSoftwareDefined about gapEETimedNodeSoftwareOpen
    /*
     * Defined at architecture level by this package: ten single-responsibility
     * software elements across all four active compute nodes, execution
     * runtime layers, five local node-level HALs, VSS typing at software
     * ports, pre-run startup identity gating, motion set-point output and ten
     * SoftwareToNodeAssignment allocations onto the imported compute nodes of
     * DE4SDV_EENetworkTimingPhysicalEERealization. Concrete source code,
     * runtime selection and Phase 10 execution stay open in
     * gapEETimedSwRuntimeNotSelected and gapEETimedSwImplementationOpen.
     */

  comment eeTimedPhase8SwConfigRolesRefined about gapEETimedConfigurationNamedByRole
    /*
     * Refined by software element: concrete files bind in Phase 10 to
     * EETimedNetworkIdentityRecorderService (identity manifest),
     * EETimedNetworkGatewayService and EETimedBackgroundTrafficService
     * (IEEE 802.1Q VLAN PCP and route settings), clock-sync software
     * (IEEE 802.1AS and CanTSyn parameters), and zone gateway routing entries.
     * Concrete repository file paths wait for Phase 10 implementation.
     */

  comment eeTimedPhase8SwBaselinePreserved about asmEETimingBuildsOnINC001Baseline
    /*
     * Preserved in software: EETimedNetworkGatewayService,
     * EETimedActuationZoneGatewayFirmware and EETimedActuationControlFirmware
     * reuse the 24-byte CAN FD driving-command frame, IEEE 1722 ACF_CAN
     * encapsulation, direct S-CORE intake without a vehicle signal broker,
     * DE4SDV_VSS_Extensions command signals and motion set-point output
     * without vehicle speed feedback.
     */

  comment eeTimedPhase8SwOutOfScopeKept about eeTimingSensorFeedbackOutOfScope, eeTimingDiagnosticsOtaOutOfScope, eeTimingVariabilityOutOfScope
    /*
     * Scope boundaries kept in software: EETimedSmartVehicleActuatorsContext
     * and EETimedNonActuationSinkContext are sink-only with zero return paths,
     * pre-run startup identity readback adds no runtime diagnostics or updates,
     * and local node HALs keep DE4SDV_SDVPlatformStack untouched.
     */

  /* ─── Open gaps of the software realization ─── */

  item gapEETimedSwRuntimeNotSelected : IncrementGap {
    doc /*
     * EETimedCentralSoftwareStack references generic main-side OSPlatformLayer
     * and EclipseSCORE layers. Both zone software stacks and
     * EETimedActuationSoftwareStack use abstract EETimedEmbeddedRuntimeLayer.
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

  item gapEETimedSwImplementationOpen : IncrementGap {
    doc /*
     * This package defines the ten software elements, local HAL contracts,
     * twelve signal mappings and ten compute-node assignments of INC-EE-002.
     * No runnable timed service, firmware binary, HAL adapter, IEEE 802.1Q
     * shaping configuration file or IEEE 802.1AS and CanTSyn daemon exists for
     * INC-EE-002 in the repository. Implementation and executed verdicts
     * belong to Phase 10.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * All five C++20 S-CORE node binaries, HAL adapters, campaign runner and
     * thirteen evaluators ran at merged commit eb23f669 (ee-timed-c2-20261206,
     * 13/13 pass verdicts). The record stays so earlier references keep their
     * subject.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }

  /* ─── Concerns and views of the software realization ─── */

  concern eeTimedSoftwareStructureConcern : PhysicalStructureConcern {
    doc /*
     * System architects and software developers need the software elements,
     * execution layers and local node-level HAL boundaries on all four active
     * compute nodes of INC-EE-002. Those nodes are the central computer
     * network side, both zone controllers and the actuation ECU. This view
     * shows them without redeclaring compute nodes.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view eeNetworkTimingSoftwareStructureView {
    viewpoint eeTimedSwStructureViewpoint : PhysicalStructureDefinitionViewpoint {
      frame eeTimedSoftwareStructureConcern;
    }
    expose eeTimedVehicleNetworkSoftwareSystem;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedScoreCommandContext;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedBackgroundSourceContext;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwCentralOS;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwCentralSCORE;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkIdentityRecorderService;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkGatewayService;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedBackgroundTrafficService;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralClockSyncService;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedSwActZoneRuntime;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActZoneNetworkHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneGatewayFirmware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneClockSyncFirmware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedSwOtherZoneRuntime;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneNetworkHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneBackgroundFirmware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneClockSyncFirmware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActRuntime;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationNetworkHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationOutputHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationControlFirmware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationClockSyncFirmware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSmartVehicleActuatorsContext;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedNonActuationSinkContext;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    render asTreeDiagram;
  }

  concern eeTimedSoftwareLogicalMappingConcern : PhysicalLogicalMappingConcern {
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

  view eeNetworkTimingSoftwareLogicalMappingView : MVD::MatrixView {
    viewpoint eeTimedSwLogicalMappingViewpoint : PhysicalLogicalMappingViewpoint {
      frame eeTimedSoftwareLogicalMappingConcern;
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
      expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkIdentityRecorderService;
      expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkGatewayService;
      expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedBackgroundTrafficService;
      expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralClockSyncService;
      expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneGatewayFirmware;
      expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneClockSyncFirmware;
      expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneBackgroundFirmware;
      expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneClockSyncFirmware;
      expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationControlFirmware;
      expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationClockSyncFirmware;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_EENetworkTimingPhysicalSoftwareRealization::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  concern eeTimedSoftwareExchangeConcern : PhysicalInternalExchangeConcern {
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

  view eeNetworkTimingSoftwareExchangeView {
    doc /*
     * Software and local node-level HAL exchange paths inside
     * eeTimedVehicleNetworkSoftwareSystem (eeTimedSoftwareExchangeConcern).
     * They cover S-CORE command ingress, startup identity readiness gating,
     * both driving-command routes and isolated competing background traffic.
     * They also cover IEEE 802.1AS and CanTSyn clock synchronization, local
     * synchronized clock supply, three-node startup identity readback and
     * actuator motion set-point output. Each edge joins an out port to an in
     * port of the same typed item.
     */
    viewpoint eeTimedSwExchangeViewpoint : PhysicalInternalExchangeViewpoint {
      frame eeTimedSoftwareExchangeConcern;
    }
    expose eeTimedVehicleNetworkSoftwareSystem;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedScoreCommandContext;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedScoreCommandContext::eeTimedSwScoreSourceOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedBackgroundSourceContext;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedBackgroundSourceContext::eeTimedSwBgSourceOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwCentralCmdIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwCentralBgIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwCentralBackboneCmdOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwCentralBackboneBgOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwCentralBackboneClkOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwCentralDirectCmdOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwCentralDirectClkOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwCentralBackboneIdIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwCentralDirectIdIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL::eeTimedSwCentralHalBackboneCmdTxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL::eeTimedSwCentralHalBackboneCmdTxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL::eeTimedSwCentralHalBackboneBgTxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL::eeTimedSwCentralHalBackboneBgTxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL::eeTimedSwCentralHalBackboneClkTxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL::eeTimedSwCentralHalBackboneClkTxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL::eeTimedSwCentralHalDirectCmdTxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL::eeTimedSwCentralHalDirectCmdTxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL::eeTimedSwCentralHalDirectClkTxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL::eeTimedSwCentralHalDirectClkTxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL::eeTimedSwCentralHalBackboneIdRxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL::eeTimedSwCentralHalBackboneIdRxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL::eeTimedSwCentralHalDirectIdRxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralNetworkHAL::eeTimedSwCentralHalDirectIdRxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkIdentityRecorderService;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkIdentityRecorderService::eeTimedSwRecBackboneIdIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkIdentityRecorderService::eeTimedSwRecDirectIdIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkIdentityRecorderService::eeTimedSwRecReadyOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkGatewayService;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkGatewayService::eeTimedSwGwReadyIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkGatewayService::eeTimedSwGwScoreCmdIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkGatewayService::eeTimedSwGwLocalClockIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkGatewayService::eeTimedSwGwBackboneCmdOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedNetworkGatewayService::eeTimedSwGwDirectCmdOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedBackgroundTrafficService;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedBackgroundTrafficService::eeTimedSwBgBoundaryIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedBackgroundTrafficService::eeTimedSwBgBackboneOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralClockSyncService;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralClockSyncService::eeTimedSwCentralClkBackboneOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralClockSyncService::eeTimedSwCentralClkDirectOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedCentralClockSyncService::eeTimedSwCentralClkLocalOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwIdentityReadyGate;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwCentralLocalClockToGateway;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwGwToBackboneHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwGwToDirectHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwBgToBackboneHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwClkToBackboneHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwClkToDirectHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwBackboneIdFromHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedCentralSoftware::eeTimedSwDirectIdFromHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedSwActZoneBackboneCmdIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedSwActZoneBusCmdOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedSwActZoneBackboneClkIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedSwActZoneBusClkOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedSwActZoneBusIdIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedSwActZoneBackboneIdOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActZoneNetworkHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActZoneNetworkHAL::eeTimedSwActZoneHalBackboneCmdRxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActZoneNetworkHAL::eeTimedSwActZoneHalBackboneCmdRxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActZoneNetworkHAL::eeTimedSwActZoneHalBusCmdTxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActZoneNetworkHAL::eeTimedSwActZoneHalBusCmdTxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActZoneNetworkHAL::eeTimedSwActZoneHalBackboneClkRxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActZoneNetworkHAL::eeTimedSwActZoneHalBackboneClkRxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActZoneNetworkHAL::eeTimedSwActZoneHalBusClkTxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActZoneNetworkHAL::eeTimedSwActZoneHalBusClkTxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActZoneNetworkHAL::eeTimedSwActZoneHalBusIdRxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActZoneNetworkHAL::eeTimedSwActZoneHalBusIdRxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActZoneNetworkHAL::eeTimedSwActZoneHalBackboneIdTxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActZoneNetworkHAL::eeTimedSwActZoneHalBackboneIdTxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneGatewayFirmware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneGatewayFirmware::eeTimedSwActZoneFwCmdIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneGatewayFirmware::eeTimedSwActZoneFwFrameOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneGatewayFirmware::eeTimedSwActZoneFwBusIdIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneGatewayFirmware::eeTimedSwActZoneFwBackboneIdOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneClockSyncFirmware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneClockSyncFirmware::eeTimedSwActZoneFwClkIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedActuationZoneClockSyncFirmware::eeTimedSwActZoneFwCanClkOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedSwActZoneCmdFromHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedSwActZoneFrameToHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedSwActZoneClkFromHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedSwActZoneCanClkToHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedSwActZoneBusIdFromHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationZoneSoftware::eeTimedSwActZoneBackboneIdToHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedSwOtherZoneBackboneBgIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedSwOtherZoneSinkBgOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedSwOtherZoneBackboneClkIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedSwOtherZoneBackboneIdOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneNetworkHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneNetworkHAL::eeTimedSwOtherZoneHalBackboneBgRxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneNetworkHAL::eeTimedSwOtherZoneHalBackboneBgRxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneNetworkHAL::eeTimedSwOtherZoneHalSinkBgTxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneNetworkHAL::eeTimedSwOtherZoneHalSinkBgTxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneNetworkHAL::eeTimedSwOtherZoneHalBackboneClkRxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneNetworkHAL::eeTimedSwOtherZoneHalBackboneClkRxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneNetworkHAL::eeTimedSwOtherZoneHalBackboneIdTxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneNetworkHAL::eeTimedSwOtherZoneHalBackboneIdTxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneBackgroundFirmware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneBackgroundFirmware::eeTimedSwOtherZoneFwBgIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneBackgroundFirmware::eeTimedSwOtherZoneFwBgOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneBackgroundFirmware::eeTimedSwOtherZoneFwBackboneIdOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneClockSyncFirmware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedOtherZoneClockSyncFirmware::eeTimedSwOtherZoneFwClockIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedSwOtherZoneBgFromHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedSwOtherZoneBgToHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedSwOtherZoneClkFromHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedOtherZoneSoftware::eeTimedSwOtherZoneIdToHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActZoneCmdIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActDirectCmdIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActZoneClkIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActDirectClkIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActZoneIdOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActDirectIdOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActSetpointOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationNetworkHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationNetworkHAL::eeTimedSwActHalZoneCmdRxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationNetworkHAL::eeTimedSwActHalZoneCmdRxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationNetworkHAL::eeTimedSwActHalDirectCmdRxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationNetworkHAL::eeTimedSwActHalDirectCmdRxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationNetworkHAL::eeTimedSwActHalZoneClkRxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationNetworkHAL::eeTimedSwActHalZoneClkRxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationNetworkHAL::eeTimedSwActHalDirectClkRxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationNetworkHAL::eeTimedSwActHalDirectClkRxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationNetworkHAL::eeTimedSwActHalZoneIdTxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationNetworkHAL::eeTimedSwActHalZoneIdTxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationNetworkHAL::eeTimedSwActHalDirectIdTxIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationNetworkHAL::eeTimedSwActHalDirectIdTxOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationOutputHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationOutputHAL::eeTimedSwActOutHalIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationOutputHAL::eeTimedSwActOutHalOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationControlFirmware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationControlFirmware::eeTimedSwActFwZoneCmdIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationControlFirmware::eeTimedSwActFwDirectCmdIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationControlFirmware::eeTimedSwActFwLocalClockIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationControlFirmware::eeTimedSwActFwZoneIdOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationControlFirmware::eeTimedSwActFwDirectIdOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationControlFirmware::eeTimedSwActFwAppliedOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationClockSyncFirmware;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationClockSyncFirmware::eeTimedSwActClkZoneIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationClockSyncFirmware::eeTimedSwActClkDirectIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedActuationClockSyncFirmware::eeTimedSwActClockReadingOut;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActZoneCmdFromHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActDirectCmdFromHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActZoneClkFromHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActDirectClkFromHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActLocalClockToControl;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActAppliedToOutputHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActZoneIdToHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedActuationSoftware::eeTimedSwActDirectIdToHAL;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSmartVehicleActuatorsContext;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSmartVehicleActuatorsContext::eeTimedSwActuatorTargetIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedNonActuationSinkContext;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedNonActuationSinkContext::eeTimedSwNonActuationSinkIn;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwScoreEventToCentral;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwCompetingBgToCentral;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwBackboneCmdExchange;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwZoneBusCmdExchange;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwDirectLinkCmdExchange;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwBackboneBgExchange;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwBgToNonActuationSink;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwBackboneClkToActZone;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwBackboneClkToOtherZone;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwZoneBusClkToActECU;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwDirectLinkClkToActECU;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwZoneBusIdReadback;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwBackboneActZoneIdReadback;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwBackboneOtherZoneIdReadback;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwDirectLinkIdReadback;
    expose eeTimedVehicleNetworkSoftwareSystem::eeTimedSwActuatorSetpointToVehicle;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::InterfaceUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    render asInterconnectionDiagram;
  }
}
