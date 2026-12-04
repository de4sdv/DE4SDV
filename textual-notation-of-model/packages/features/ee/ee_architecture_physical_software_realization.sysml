/*
 * DE4SDV E/E architecture physical software realization.
 *
 * INC-EE-001, phase 8 (second package): the software realization of the
 * vehicle network. What software elements, execution layers and local
 * node-level hardware abstraction boundaries realize the three logical
 * elements of phase 7 on the compute nodes that the E/E realization declares,
 * and how does each software element assign to its compute node?
 *
 * Decisions carried into this package:
 *
 * - Phase 8 split and direct CAN FD framing (owner decisions of 2026-11-26):
 *   the E/E realization declares the four vehicle compute nodes, the links
 *   and the CAN FD / IEEE 1722 carriers; this software realization imports
 *   those compute nodes and never declares them again, and assigns each
 *   software element to its compute node by a typed SoftwareToNodeAssignment
 *   allocation (structural placement only; deployedTo stays retired). No
 *   vehicle signal broker sits between the Eclipse S-CORE take and the CAN FD
 *   command frame.
 * - Startup identity readback (the startup identity readback decision of
 *   2026-11-29): before the network gateway service takes the first driving
 *   command of each run, the zone gateway firmware and the actuation control
 *   firmware send their startup identity frames across their local network
 *   HALs and the existing topology links to the network identity recorder
 *   service on the central computer. Once the recorder writes the run's
 *   network identity record file, it releases a local readiness signal to the
 *   network gateway service so no driving command enters before REQ-EE-010 is
 *   recorded.
 * - Actuation output contract (owner decision of 2026-11-29): the actuation
 *   control firmware hands the applied steering angle and acceleration
 *   motion set-points (or the stop-response deceleration of 4 m/s² with held
 *   steering angle, or 0° before any valid command) across a local actuator
 *   output HAL directly to smart low-level vehicle actuators. The actuation
 *   ECU needs no vehicle speed input inside this increment
 *   (eeSensorDataOutOfScope stays intact).
 * - Local node-level HAL boundary (owner decision of 2026-11-29): each active
 *   compute node separates its vehicle-network software from node hardware
 *   through a local node-level HAL inside this package without altering
 *   DE4SDV_SDVPlatformStack. The central computer's network side runs on the
 *   main-side OSPlatformLayer and EclipseSCORE layers of the platform stack
 *   above EECentralNetworkHAL, whereas the actuation zone controller and the
 *   actuation ECU run on an MCU-class embedded runtime layer
 *   (EEEmbeddedRuntimeLayer) above their own local network and actuator HALs.
 *
 * Placement and software structure:
 *
 * - Four software elements inside the #PhysicalSoftwareRealization root realize
 *   the three logical elements of phase 7: EENetworkIdentityRecorderService
 *   carries eeIdentityRecorder; EENetworkGatewayService and
 *   EEZoneGatewayFirmware carry eeCommandCarrier; and
 *   EEActuationControlFirmware carries eeActuationEnd.
 * - Four SoftwareToNodeAssignment allocations place those four software
 *   elements onto three imported compute nodes of
 *   DE4SDV_EEArchitecturePhysicalEERealization: both central services onto
 *   eeCentralComputer, EEZoneGatewayFirmware onto eeActuationZoneController,
 *   and EEActuationControlFirmware onto eeActuationECU. The other zone
 *   controller (eeOtherZoneController) lies on neither route (REQ-EE-003),
 *   carries no logical element and receives no software assignment.
 * - VSS at the software ports: DrivingCommandEventPayload at the Eclipse
 *   S-CORE boundary, EECommandFrame at the gateway and actuation network
 *   ports, and EESwActuatorMotionSetpoint at the actuator output HAL carry
 *   Vehicle_ADAS_Driving_Command_SteeringAngle and
 *   Vehicle_ADAS_Driving_Command_Acceleration from DE4SDV_VSS_Extensions. The
 *   detection parts (issueTime, sequenceCount, checkValue), the startup
 *   identity frames and packets, and the local startup readiness signal are
 *   protocol or configuration items, no vehicle signal. No VSS extension is
 *   added.
 *
 * Alternatives recorded and not selected:
 *
 * - ALT-EE-SW-STACKHAL-001: adding an MCU HAL variation layer directly into
 *   DE4SDV_SDVPlatformStack now. The product-line stack describes one central
 *   SoC and its feature model has no E/E topology variability yet
 *   (eeVariabilityOutOfScope), so changing the shared platform stack before
 *   the increment's lifecycle decision is premature.
 * - ALT-EE-SW-SPEEDLOOP-001: feeding vehicle speed back into the actuation
 *   ECU to run a closed-loop wheel-torque or brake-pressure controller inside
 *   INC-EE-001. Sensor data up from CAN is out of scope
 *   (eeSensorDataOutOfScope), and smart low-level actuators accept motion
 *   set-points directly.
 *
 * The three node software stacks (central computer network side, actuation
 * zone controller, actuation ECU) are inside System 1. The Eclipse S-CORE
 * command source and the smart low-level vehicle actuators are System 1
 * context elements outside the vehicle network boundary; the software testbed
 * that stands in for the nodes, links and vehicle on the bench is System 2,
 * and no part here models a bench host. An allocation or
 * SoftwareToNodeAssignment here is a structural responsibility or placement
 * relation only, no deployment, execution, scheduling, safety isolation or
 * runtime claim; a signal mapping is no interoperability claim. Nothing in
 * this package claims that a requirement is met, that a case ran or that the
 * bench has shown anything.
 */
package DE4SDV_EEArchitecturePhysicalSoftwareRealization {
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
  private import DE4SDV_EEArchitectureFraming::EEVehicleNetworkSystem;
  private import DE4SDV_EEArchitectureFraming::gapEEActuationEnd;
  private import DE4SDV_EEArchitectureFraming::gapEEStackAndNetworkBoundary;
  private import DE4SDV_EEArchitectureFraming::asmEEScoreCommandSource;
  private import DE4SDV_EEArchitectureFraming::eeSensorDataOutOfScope;
  private import DE4SDV_EEArchitectureFunctionalArchitecture::EEActuationOutput;
  private import DE4SDV_EEArchitectureLogicalArchitecture::EEVehicleNetworkLogicalSystem;
  private import DE4SDV_EEArchitecturePhysicalEERealization::eeVehicleNetworkPhysicalSystem;
  private import DE4SDV_EEArchitecturePhysicalEERealization::EEBoundaryCommandIn;
  private import DE4SDV_EEArchitecturePhysicalEERealization::EECommandPacketOut;
  private import DE4SDV_EEArchitecturePhysicalEERealization::EECommandPacketIn;
  private import DE4SDV_EEArchitecturePhysicalEERealization::EECommandFrameOut;
  private import DE4SDV_EEArchitecturePhysicalEERealization::EECommandFrameIn;
  private import DE4SDV_EEArchitecturePhysicalEERealization::EENodeIdentityPacketOut;
  private import DE4SDV_EEArchitecturePhysicalEERealization::EENodeIdentityPacketIn;
  private import DE4SDV_EEArchitecturePhysicalEERealization::EENodeIdentityFrameOut;
  private import DE4SDV_EEArchitecturePhysicalEERealization::EENodeIdentityFrameIn;
  private import DE4SDV_EEArchitecturePhysicalEERealization::gapEENodeSoftwareOpen;
  private import DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_Acceleration;
  private import DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_SteeringAngle;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* ─── Software-contract items and ports added by this package ─── */

  item def EESwIdentityReady {
    doc /*
     * Local startup readiness notification on the central computer
     * (REQ-EE-010, the startup identity readback decision of 2026-11-29).
     * First, EENetworkIdentityRecorderService collects the remote startup
     * identity reports and writes the run's network identity record file.
     * Once written, it notifies EENetworkGatewayService so the gateway may
     * take the first driving command of the run. Local process coordination,
     * no vehicle signal (MAP-EE-SW-IDENTITY-READBACK).
     */
  }

  item def EESwActuatorMotionSetpoint :> EEActuationOutput {
    doc /*
     * Applied motion set-points crossing the actuation ECU's local actuator
     * output HAL to smart low-level vehicle actuators (owner decision of
     * 2026-11-29). They carry the steering angle and acceleration of the last
     * valid driving command applied. In a stop response, they carry 4 m/s²
     * deceleration with the held steering angle, or 0° before any valid
     * command. Beside the inherited ISQ quantities of EEActuationOutput, this
     * item carries values typed by two DE4SDV_VSS_Extensions command signals.
     * They are eeSwSteeringAngleSignal in degrees (positive to the left) and
     * eeSwAccelerationSignal in m/s² (negative to decelerate). It carries no
     * detection part and needs no vehicle speed input
     * (MAP-EE-SW-ACTUATION-OUTPUT-HAL).
     */
    attribute eeSwSteeringAngleSignal : Vehicle_ADAS_Driving_Command_SteeringAngle;
    attribute eeSwAccelerationSignal : Vehicle_ADAS_Driving_Command_Acceleration;
  }

  port def EESwIdentityReadyOut {
    doc /*
     * The startup readiness output leaving EENetworkIdentityRecorderService
     * once the run's network identity record is written.
     */
    out item eeSwIdentityReady : EESwIdentityReady;
  }
  port def EESwIdentityReadyIn {
    doc /*
     * The startup readiness input gating EENetworkGatewayService before it
     * takes the first driving command of a run.
     */
    in item eeSwIdentityReady : EESwIdentityReady;
  }
  port def EESwActuatorSetpointOut {
    doc /*
     * The applied motion set-points leaving the actuation control firmware or
     * the actuation output HAL towards smart low-level vehicle actuators.
     */
    out item eeSwActuatorSetpoint : EESwActuatorMotionSetpoint;
  }
  port def EESwActuatorSetpointIn {
    doc /*
     * The applied motion set-points entering the actuation output HAL or the
     * smart low-level vehicle actuators.
     */
    in item eeSwActuatorSetpoint : EESwActuatorMotionSetpoint;
  }

  /* ─── Execution runtime and local node-level HAL layers (no allocation) ─── */

  part def EEEmbeddedRuntimeLayer :> ExecutionRuntime {
    doc /*
     * Abstract microcontroller embedded runtime and basic software layer for
     * the zone controller and the actuation ECU (RTOS scheduler, timer and
     * interrupt services). Typed generically here without selecting a
     * specific RTOS or board (concrete MCU runtime selection stays open for
     * phase 9 and implementation, gapEESwRuntimeNotSelected). Carries no
     * logical element and receives no allocation.
     */
  }

  part def EECentralNetworkHAL {
    doc /*
     * Local node-level network and clock HAL on the central computer's
     * network side (owner decision of 2026-11-29). Isolates the central
     * computer's vehicle-network services from Ethernet IEEE 1722 socket/NIC
     * driver mechanics, direct CAN FD controller/driver mechanics and local
     * vehicle-clock readback. Carries each outbound command frame or packet
     * and each inbound startup identity frame or packet unchanged, computing
     * no detection part (REQ-EE-007). Carries no logical element and receives
     * no allocation.
     */
    port eeSwCentralHalBackboneTxIn : EECommandPacketIn;
    port eeSwCentralHalDirectTxIn : EECommandFrameIn;
    port eeSwCentralHalBackboneTxOut : EECommandPacketOut;
    port eeSwCentralHalDirectTxOut : EECommandFrameOut;
    port eeSwCentralHalBackboneIdRxIn : EENodeIdentityPacketIn;
    port eeSwCentralHalDirectIdRxIn : EENodeIdentityFrameIn;
    port eeSwCentralHalBackboneIdRxOut : EENodeIdentityPacketOut;
    port eeSwCentralHalDirectIdRxOut : EENodeIdentityFrameOut;
  }

  part def EEZoneNetworkHAL {
    doc /*
     * Local node-level microcontroller network HAL on the actuation zone
     * controller (owner decision of 2026-11-29). Abstracts the MCU's Ethernet
     * IEEE 1722 controller driver and zone CAN FD controller/transceiver
     * driver from EEZoneGatewayFirmware. Carries command packets, command
     * frames and startup identity frames unchanged and computes no detection
     * part (REQ-EE-007). Carries no logical element and receives no
     * allocation.
     */
    port eeSwZoneHalBackboneRxIn : EECommandPacketIn;
    port eeSwZoneHalBackboneRxOut : EECommandPacketOut;
    port eeSwZoneHalBusTxIn : EECommandFrameIn;
    port eeSwZoneHalBusTxOut : EECommandFrameOut;
    port eeSwZoneHalBusIdRxIn : EENodeIdentityFrameIn;
    port eeSwZoneHalBusIdRxOut : EENodeIdentityFrameOut;
    port eeSwZoneHalBackboneIdTxIn : EENodeIdentityPacketIn;
    port eeSwZoneHalBackboneIdTxOut : EENodeIdentityPacketOut;
  }

  part def EEActuationNetworkHAL {
    doc /*
     * Local node-level microcontroller CAN FD and clock HAL on the actuation
     * ECU (owner decision of 2026-11-29). Abstracts the zone-bus CAN FD
     * channel driver, the direct-link CAN FD channel driver and arrival
     * vehicle-clock readback from EEActuationControlFirmware. Carries command
     * frames and startup identity frames unchanged and computes no detection
     * part (REQ-EE-007). Carries no logical element and receives no
     * allocation.
     */
    port eeSwActHalZoneRxIn : EECommandFrameIn;
    port eeSwActHalZoneRxOut : EECommandFrameOut;
    port eeSwActHalDirectRxIn : EECommandFrameIn;
    port eeSwActHalDirectRxOut : EECommandFrameOut;
    port eeSwActHalZoneIdTxIn : EENodeIdentityFrameIn;
    port eeSwActHalZoneIdTxOut : EENodeIdentityFrameOut;
    port eeSwActHalDirectIdTxIn : EENodeIdentityFrameIn;
    port eeSwActHalDirectIdTxOut : EENodeIdentityFrameOut;
  }

  part def EEActuationOutputHAL {
    doc /*
     * Local node-level actuator output HAL on the actuation ECU (owner
     * decision of 2026-11-29). It translates the applied steering angle and
     * acceleration motion set-points of EEActuationControlFirmware into the
     * actuator output interface. Smart low-level steering, drive and brake
     * actuators consume that interface, with no vehicle speed feedback inside
     * this increment (eeSensorDataOutOfScope). Carries no logical element and
     * receives no allocation.
     */
    port eeSwActOutHalIn : EESwActuatorSetpointIn;
    port eeSwActOutHalOut : EESwActuatorSetpointOut;
  }

  /* ─── The four software elements ─── */

  part def EENetworkIdentityRecorderService {
    doc /*
     * Carries the identity recorder of phase 7 on the central computer as a
     * standalone DE4SDV Eclipse S-CORE service on the main-side OS. The
     * platform launcher starts it first, before EENetworkGatewayService takes
     * any driving command (REQ-EE-010). It receives the actuation zone
     * controller's startup identity packets over the Ethernet backbone
     * through EECentralNetworkHAL. It also receives the actuation ECU's
     * startup identity frame over the active route through
     * EECentralNetworkHAL (the startup identity readback decision of
     * 2026-11-29). It combines them with the central computer's build commit,
     * source difference, configuration SHA-256 hashes and external settings.
     * It writes the run's network identity record file, a System 1
     * self-report that System 2 only reads. Once written, it releases
     * EESwIdentityReady to EENetworkGatewayService. Assigned to
     * eeCentralComputer via SoftwareToNodeAssignment. On the bench a testbed
     * process stands in for it.
     */
    port eeSwRecBackboneIdIn : EENodeIdentityPacketIn;
    port eeSwRecDirectIdIn : EENodeIdentityFrameIn;
    port eeSwRecReadyOut : EESwIdentityReadyOut;
  }

  part def EENetworkGatewayService {
    doc /*
     * Carries the command carrier of phase 7 on the central computer's
     * network side: a DE4SDV Eclipse S-CORE mw::com gateway participant on
     * the main-side OS. After EENetworkIdentityRecorderService releases
     * EESwIdentityReady, it takes each DrivingCommandEventPayload at
     * eeSwGwScoreCmdIn from the Eclipse S-CORE path and nowhere else
     * (REQ-EE-002). It reads the vehicle clock through EECentralNetworkHAL
     * and packs the five parts unchanged into one EECommandFrame. It uses no
     * vehicle signal broker (owner decision of 2026-11-26) and recomputes no
     * detection part (REQ-EE-007). Selected by the route setting, it hands
     * EECentralNetworkHAL either an EECommandPacket (IEEE 1722 over backbone)
     * or an EECommandFrame (direct link). Assigned to eeCentralComputer via
     * SoftwareToNodeAssignment. On the bench a testbed process stands in for
     * it.
     */
    port eeSwGwReadyIn : EESwIdentityReadyIn;
    port eeSwGwScoreCmdIn : EEBoundaryCommandIn;
    port eeSwGwBackboneTxOut : EECommandPacketOut;
    port eeSwGwDirectTxOut : EECommandFrameOut;
  }

  part def EEZoneGatewayFirmware {
    doc /*
     * Carries the command carrier of phase 7 on the actuation zone
     * controller: embedded gateway firmware running on EEEmbeddedRuntimeLayer
     * above EEZoneNetworkHAL. For each driving command packet of the
     * configured IEEE 1722 stream from EEZoneNetworkHAL, it unpacks the
     * encapsulated EECommandFrame by its routing entry. It hands the exact
     * bytes to EEZoneNetworkHAL for the zone CAN FD bus without repacking. It
     * computes no detection part anew (REQ-EE-007) and reads no clock for the
     * driving command. At startup before the first driving command, it builds
     * its own EENodeIdentityFrame (the startup identity readback decision of
     * 2026-11-29). It encapsulates its own frame and the actuation ECU's
     * EENodeIdentityFrame from EEZoneNetworkHAL, each into an
     * EENodeIdentityPacket towards the central computer. Assigned to
     * eeActuationZoneController via SoftwareToNodeAssignment. On the bench a
     * testbed process stands in for it.
     */
    port eeSwZoneFwPacketIn : EECommandPacketIn;
    port eeSwZoneFwFrameOut : EECommandFrameOut;
    port eeSwZoneFwBusIdIn : EENodeIdentityFrameIn;
    port eeSwZoneFwBackboneIdOut : EENodeIdentityPacketOut;
  }

  part def EEActuationControlFirmware {
    doc /*
     * Carries the actuation end of phase 7 on the actuation ECU: embedded
     * actuation control firmware running on EEEmbeddedRuntimeLayer above
     * EEActuationNetworkHAL and EEActuationOutputHAL. At startup before the
     * first driving command (the startup identity readback decision of
     * 2026-11-29), it sends its EENodeIdentityFrame through
     * EEActuationNetworkHAL on the active route. For each incoming
     * EECommandFrame from the zone CAN FD bus or direct link, it reads
     * arrival time from EEActuationNetworkHAL. It validates the CRC-32 check
     * value, sequence count against reference count, and issue-time age of no
     * more than 100 ms (REQ-EE-006, REQ-EE-008). Valid commands update the
     * applied steering angle and acceleration motion set-points handed to
     * EEActuationOutputHAL (owner decision of 2026-11-29); invalid commands
     * change nothing. Once more than 200 ms pass with no valid command, it
     * latches the stop response from no later than 300 ms (REQ-EE-009). That
     * stop response lasts until the run ends and needs no vehicle speed. It
     * outputs 4 m/s² deceleration with the held steering angle, or 0° before
     * any valid command. Assigned to eeActuationECU via
     * SoftwareToNodeAssignment. On the bench a testbed process stands in for
     * it.
     */
    port eeSwActFwZoneRxIn : EECommandFrameIn;
    port eeSwActFwDirectRxIn : EECommandFrameIn;
    port eeSwActFwZoneIdOut : EENodeIdentityFrameOut;
    port eeSwActFwDirectIdOut : EENodeIdentityFrameOut;
    port eeSwActFwAppliedOut : EESwActuatorSetpointOut;
  }

  /* ─── Node software stacks (software and layers per active compute node) ─── */

  part def EECentralSoftwareStack {
    doc /*
     * Software and execution layers placed on the central computer's network
     * side (imported compute node eeCentralComputer, not redeclared here).
     * Runs on the central SoC's main-side OSPlatformLayer and EclipseSCORE
     * layers of DE4SDV_SDVPlatformStack above EECentralNetworkHAL, keeping
     * the guest/hypervisor side separate. Carries no logical element itself;
     * its two services carry eeIdentityRecorder and eeCommandCarrier.
     */
    port eeSwCentralCmdIn : EEBoundaryCommandIn;
    port eeSwCentralBackboneOut : EECommandPacketOut;
    port eeSwCentralDirectOut : EECommandFrameOut;
    port eeSwCentralBackboneIdIn : EENodeIdentityPacketIn;
    port eeSwCentralDirectIdIn : EENodeIdentityFrameIn;
    ref part eeSwCentralOS : OSPlatformLayer;
    ref part eeSwCentralSCORE : EclipseSCORE;
    part eeCentralNetworkHAL : EECentralNetworkHAL;
    part eeNetworkIdentityRecorderService : EENetworkIdentityRecorderService;
    part eeNetworkGatewayService : EENetworkGatewayService;

    bind eeSwCentralCmdIn = eeNetworkGatewayService.eeSwGwScoreCmdIn;
    bind eeSwCentralBackboneOut = eeCentralNetworkHAL.eeSwCentralHalBackboneTxOut;
    bind eeSwCentralDirectOut = eeCentralNetworkHAL.eeSwCentralHalDirectTxOut;
    bind eeSwCentralBackboneIdIn = eeCentralNetworkHAL.eeSwCentralHalBackboneIdRxIn;
    bind eeSwCentralDirectIdIn = eeCentralNetworkHAL.eeSwCentralHalDirectIdRxIn;

    connection eeSwIdentityReadyGate
      connect eeNetworkIdentityRecorderService.eeSwRecReadyOut to eeNetworkGatewayService.eeSwGwReadyIn;
    connection eeSwGatewayToBackboneHAL
      connect eeNetworkGatewayService.eeSwGwBackboneTxOut to eeCentralNetworkHAL.eeSwCentralHalBackboneTxIn;
    connection eeSwGatewayToDirectHAL
      connect eeNetworkGatewayService.eeSwGwDirectTxOut to eeCentralNetworkHAL.eeSwCentralHalDirectTxIn;
    connection eeSwBackboneIdFromHAL
      connect eeCentralNetworkHAL.eeSwCentralHalBackboneIdRxOut to eeNetworkIdentityRecorderService.eeSwRecBackboneIdIn;
    connection eeSwDirectIdFromHAL
      connect eeCentralNetworkHAL.eeSwCentralHalDirectIdRxOut to eeNetworkIdentityRecorderService.eeSwRecDirectIdIn;
  }

  part def EEZoneSoftwareStack {
    doc /*
     * Software and execution layers placed on the actuation zone controller
     * (imported compute node eeActuationZoneController, not redeclared here).
     * Runs EEZoneGatewayFirmware on MCU-class EEEmbeddedRuntimeLayer above
     * EEZoneNetworkHAL. Carries no logical element itself.
     */
    port eeSwZoneBackboneIn : EECommandPacketIn;
    port eeSwZoneBusOut : EECommandFrameOut;
    port eeSwZoneBusIdIn : EENodeIdentityFrameIn;
    port eeSwZoneBackboneIdOut : EENodeIdentityPacketOut;
    part eeSwZoneRuntime : EEEmbeddedRuntimeLayer;
    part eeZoneNetworkHAL : EEZoneNetworkHAL;
    part eeZoneGatewayFirmware : EEZoneGatewayFirmware;

    bind eeSwZoneBackboneIn = eeZoneNetworkHAL.eeSwZoneHalBackboneRxIn;
    bind eeSwZoneBusOut = eeZoneNetworkHAL.eeSwZoneHalBusTxOut;
    bind eeSwZoneBusIdIn = eeZoneNetworkHAL.eeSwZoneHalBusIdRxIn;
    bind eeSwZoneBackboneIdOut = eeZoneNetworkHAL.eeSwZoneHalBackboneIdTxOut;

    connection eeSwZoneRxPacketFromHAL
      connect eeZoneNetworkHAL.eeSwZoneHalBackboneRxOut to eeZoneGatewayFirmware.eeSwZoneFwPacketIn;
    connection eeSwZoneTxFrameToHAL
      connect eeZoneGatewayFirmware.eeSwZoneFwFrameOut to eeZoneNetworkHAL.eeSwZoneHalBusTxIn;
    connection eeSwZoneRxIdFromHAL
      connect eeZoneNetworkHAL.eeSwZoneHalBusIdRxOut to eeZoneGatewayFirmware.eeSwZoneFwBusIdIn;
    connection eeSwZoneTxIdToHAL
      connect eeZoneGatewayFirmware.eeSwZoneFwBackboneIdOut to eeZoneNetworkHAL.eeSwZoneHalBackboneIdTxIn;
  }

  part def EEActuationSoftwareStack {
    doc /*
     * Software and execution layers placed on the actuation ECU (imported
     * compute node eeActuationECU, not redeclared here). Runs
     * EEActuationControlFirmware on MCU-class EEEmbeddedRuntimeLayer above
     * EEActuationNetworkHAL and EEActuationOutputHAL. Carries no logical
     * element itself.
     */
    port eeSwActZoneIn : EECommandFrameIn;
    port eeSwActDirectIn : EECommandFrameIn;
    port eeSwActZoneIdOut : EENodeIdentityFrameOut;
    port eeSwActDirectIdOut : EENodeIdentityFrameOut;
    port eeSwActSetpointOut : EESwActuatorSetpointOut;
    part eeSwActRuntime : EEEmbeddedRuntimeLayer;
    part eeActuationNetworkHAL : EEActuationNetworkHAL;
    part eeActuationOutputHAL : EEActuationOutputHAL;
    part eeActuationControlFirmware : EEActuationControlFirmware;

    bind eeSwActZoneIn = eeActuationNetworkHAL.eeSwActHalZoneRxIn;
    bind eeSwActDirectIn = eeActuationNetworkHAL.eeSwActHalDirectRxIn;
    bind eeSwActZoneIdOut = eeActuationNetworkHAL.eeSwActHalZoneIdTxOut;
    bind eeSwActDirectIdOut = eeActuationNetworkHAL.eeSwActHalDirectIdTxOut;
    bind eeSwActSetpointOut = eeActuationOutputHAL.eeSwActOutHalOut;

    connection eeSwActZoneFrameFromHAL
      connect eeActuationNetworkHAL.eeSwActHalZoneRxOut to eeActuationControlFirmware.eeSwActFwZoneRxIn;
    connection eeSwActDirectFrameFromHAL
      connect eeActuationNetworkHAL.eeSwActHalDirectRxOut to eeActuationControlFirmware.eeSwActFwDirectRxIn;
    connection eeSwActAppliedToOutputHAL
      connect eeActuationControlFirmware.eeSwActFwAppliedOut to eeActuationOutputHAL.eeSwActOutHalIn;
    connection eeSwActZoneIdToHAL
      connect eeActuationControlFirmware.eeSwActFwZoneIdOut to eeActuationNetworkHAL.eeSwActHalZoneIdTxIn;
    connection eeSwActDirectIdToHAL
      connect eeActuationControlFirmware.eeSwActFwDirectIdOut to eeActuationNetworkHAL.eeSwActHalDirectIdTxIn;
  }

  /* ─── Context realizations outside the vehicle network boundary ─── */

  part def EEScoreCommandContext {
    doc /*
     * Context stand-in for the Eclipse S-CORE command source outside the
     * vehicle network boundary on the central computer. It publishes each
     * DrivingCommandEventPayload of the driver-assistance increment to
     * EENetworkGatewayService (asmEEScoreCommandSource). Carries no logical
     * element and receives no allocation. On the bench a source of the
     * testbed stands in for it.
     */
    port eeSwScoreSourceOut : DrivingCommandEventOut;
  }

  part def EESmartVehicleActuatorsContext {
    doc /*
     * Context stand-in for the vehicle's smart low-level steering, drive and
     * brake actuators outside the vehicle network boundary (owner decision of
     * 2026-11-29). It consumes the steering angle and acceleration motion
     * set-points from EEActuationOutputHAL and sends nothing back to the
     * vehicle network (eeSensorDataOutOfScope). Carries no logical element
     * and receives no allocation. On the bench the vehicle model of the
     * testbed stands in for it.
     */
    port eeSwActuatorTargetIn : EESwActuatorSetpointIn;
  }

  /* ─── The software realization composite system ─── */

  #PhysicalSoftwareRealization part def EEVehicleNetworkSoftwareSystem :> EEVehicleNetworkSystem {
    doc /*
     * The physical software realization of the vehicle network in the
     * vehicle, specializing EEVehicleNetworkSystem. It contains the three
     * node software stacks: central computer network side, actuation zone
     * controller and actuation ECU. Each stack holds its execution layers,
     * local node-level HALs and software elements, totaling four software
     * elements. They sit between the Eclipse S-CORE command source and the
     * smart low-level vehicle actuators as context. The compute nodes
     * themselves stay declared once in
     * DE4SDV_EEArchitecturePhysicalEERealization and are linked to their
     * software elements by SoftwareToNodeAssignment allocations. No part here
     * stands for an element of the bench.
     */
    ref part eeScoreCommandContext : EEScoreCommandContext;
    part eeCentralSoftware : EECentralSoftwareStack;
    part eeZoneSoftware : EEZoneSoftwareStack;
    part eeActuationSoftware : EEActuationSoftwareStack;
    ref part eeSmartVehicleActuatorsContext : EESmartVehicleActuatorsContext;

    // Boundary ingress from the Eclipse S-CORE path (REQ-EE-002).
    connection eeSwScoreEventToCentral
      connect eeScoreCommandContext.eeSwScoreSourceOut to eeCentralSoftware.eeSwCentralCmdIn;

    // Downlink driving-command exchanges across the node HALs.
    connection eeSwBackbonePacketExchange
      connect eeCentralSoftware.eeSwCentralBackboneOut to eeZoneSoftware.eeSwZoneBackboneIn;
    connection eeSwZoneBusFrameExchange
      connect eeZoneSoftware.eeSwZoneBusOut to eeActuationSoftware.eeSwActZoneIn;
    connection eeSwDirectLinkFrameExchange
      connect eeCentralSoftware.eeSwCentralDirectOut to eeActuationSoftware.eeSwActDirectIn;

    // Startup identity readback across the node HALs before the first driving command (REQ-EE-010).
    connection eeSwZoneBusIdReadback
      connect eeActuationSoftware.eeSwActZoneIdOut to eeZoneSoftware.eeSwZoneBusIdIn;
    connection eeSwBackboneIdReadback
      connect eeZoneSoftware.eeSwZoneBackboneIdOut to eeCentralSoftware.eeSwCentralBackboneIdIn;
    connection eeSwDirectLinkIdReadback
      connect eeActuationSoftware.eeSwActDirectIdOut to eeCentralSoftware.eeSwCentralDirectIdIn;

    // Actuator output HAL hand-off to smart low-level vehicle actuators.
    connection eeSwActuatorSetpointToVehicle
      connect eeActuationSoftware.eeSwActSetpointOut to eeSmartVehicleActuatorsContext.eeSwActuatorTargetIn;
  }

  part eeVehicleNetworkSoftwareSystem : EEVehicleNetworkSoftwareSystem {
    doc /*
     * The software realization of the vehicle network as the views draw it:
     * the one usage of EEVehicleNetworkSoftwareSystem. It depicts the
     * software realization of the context's vehicleNetwork and is bound to
     * nothing.
     */
  }

  /* ─── Logical-to-software allocations (allocatedTo) ─── */

  allocation eeSwRecorderToIdentityService
    allocate EEVehicleNetworkLogicalSystem::eeIdentityRecorder
    to eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkIdentityRecorderService;
  allocation eeSwCarrierToGatewayService
    allocate EEVehicleNetworkLogicalSystem::eeCommandCarrier
    to eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkGatewayService;
  allocation eeSwCarrierToZoneFirmware
    allocate EEVehicleNetworkLogicalSystem::eeCommandCarrier
    to eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneGatewayFirmware;
  allocation eeSwActuationEndToControlFirmware
    allocate EEVehicleNetworkLogicalSystem::eeActuationEnd
    to eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationControlFirmware;

  /* ─── Software-to-compute-node assignments (SoftwareToNodeAssignment) ─── */

  allocation eeAssignIdentityServiceToCentralComputer : SoftwareToNodeAssignment
    allocate eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkIdentityRecorderService
    to eeVehicleNetworkPhysicalSystem::eeCentralComputer;
  allocation eeAssignGatewayServiceToCentralComputer : SoftwareToNodeAssignment
    allocate eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkGatewayService
    to eeVehicleNetworkPhysicalSystem::eeCentralComputer;
  allocation eeAssignZoneFirmwareToActuationZoneController : SoftwareToNodeAssignment
    allocate eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneGatewayFirmware
    to eeVehicleNetworkPhysicalSystem::eeActuationZoneController;
  allocation eeAssignControlFirmwareToActuationECU : SoftwareToNodeAssignment
    allocate eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationControlFirmware
    to eeVehicleNetworkPhysicalSystem::eeActuationECU;

  /* ─── System-to-software signal mappings: one per software contract crossing ─── */

  allocation eeSwScoreBoundaryMapping : SystemToSoftwareSignalMappingCandidate
    allocate EEVehicleNetworkLogicalSystem::eeCommandCarrier
    to eeVehicleNetworkSoftwareSystem.eeCentralSoftware.eeNetworkGatewayService.eeSwGwScoreCmdIn {
    item <'MAP-EE-SW-SCORE-BOUNDARY'> eeSwScoreBoundaryMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * The mw::com driving-command event entering EENetworkGatewayService
       * from the Eclipse S-CORE path on the central computer. Carries the
       * VSS-typed steering angle and acceleration alongside the three
       * protocol detection fields unchanged (REQ-EE-002, REQ-EE-007).
       */
      attribute :>> semanticSource = "the driving command from the Eclipse S-CORE path entering EENetworkGatewayService, typed by DrivingCommandEventPayload with DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; issueTime, sequenceCount and checkValue are protocol fields, no vehicle signal";
      attribute :>> softwareContractArtifact = "the Eclipse S-CORE mw::com subscription contract of EENetworkGatewayService on the central computer, candidate";
      attribute :>> softwareContractMessage = "DrivingCommandEventPayload, one mw::com event per driving command, candidate";
      attribute :>> softwareContractField = "steeringAngle, acceleration, issueTime, sequenceCount, checkValue, exact";
      attribute :>> dataTypeAndUnit = "steeringAngle in degrees (positive left); acceleration in m/s² (negative decelerate); issueTime in seconds on the vehicle clock; sequenceCount unsigned 32-bit from 1; checkValue CRC-32";
      attribute :>> timingQualityAndState = "only after EENetworkIdentityRecorderService releases EESwIdentityReady; gateway reads vehicle clock through EECentralNetworkHAL at take";
      attribute :>> transformationRule = "none: EENetworkGatewayService copies all five fields into EECommandFrame unchanged and computes no detection part anew";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EENetworkGatewayService mw::com subscription and run the readiness probe for REQ-EE-002 and REQ-EE-005; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; assumption asmEEScoreCommandSource and gap gapEESwImplementationOpen";
    }
  }

  allocation eeSwCentralHalTxMapping : SystemToSoftwareSignalMappingCandidate
    allocate EEVehicleNetworkLogicalSystem::eeCommandCarrier
    to eeVehicleNetworkSoftwareSystem.eeCentralSoftware.eeNetworkGatewayService {
    item <'MAP-EE-SW-CENTRAL-HAL-TX'> eeSwCentralHalTxMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Outbound command hand-off from EENetworkGatewayService across
       * EECentralNetworkHAL. The configuration's route setting selects either
       * the Ethernet backbone (IEEE 1722 packet) or the direct CAN FD link
       * (CAN FD frame).
       */
      attribute :>> semanticSource = "EECommandPacket (holding EECommandFrame) on eeSwGwBackboneTxOut or EECommandFrame on eeSwGwDirectTxOut, whose command signals are Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; encapsulation and detection parts are protocol fields, no vehicle signal";
      attribute :>> softwareContractArtifact = "the EECentralNetworkHAL transmit interface (IEEE 1722 socket TX and SocketCAN CAN FD TX) and frame layout configuration, candidate";
      attribute :>> softwareContractMessage = "EECommandPacket on the zone route or EECommandFrame on the direct route, candidate";
      attribute :>> softwareContractField = "eeCarriedFrame (eeSteeringAngleSignal, eeAccelerationSignal, issueTime, sequenceCount, checkValue), exact";
      attribute :>> dataTypeAndUnit = "CAN FD payload bytes and IEEE 1722 encapsulation header; signal units as at boundary";
      attribute :>> timingQualityAndState = "one transmission per taken driving command on the configured route; EECentralNetworkHAL alters no field";
      attribute :>> transformationRule = "route setting selects exactly one outbound HAL channel per run (REQ-EE-003); bytes leave unchanged (REQ-EE-007)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EECentralNetworkHAL transmit drivers and verify REQ-EE-003, REQ-EE-004 and REQ-EE-007 in phase 10; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEEConfigurationNamedByRole and gapEESwImplementationOpen";
    }
  }

  allocation eeSwZoneGatewayHalMapping : SystemToSoftwareSignalMappingCandidate
    allocate EEVehicleNetworkLogicalSystem::eeCommandCarrier
    to eeVehicleNetworkSoftwareSystem.eeZoneSoftware.eeZoneGatewayFirmware.eeSwZoneFwFrameOut {
    item <'MAP-EE-SW-ZONE-GATEWAY-HAL'> eeSwZoneGatewayHalMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * EEZoneGatewayFirmware unpacks the driving-command frame from the
       * Ethernet backbone IEEE 1722 packet. It hands that frame unchanged
       * across EEZoneNetworkHAL onto the actuation zone CAN FD bus
       * (REQ-EE-007). This mapping also covers startup identity encapsulation
       * before the first command.
       */
      attribute :>> semanticSource = "EECommandFrame unpacked unchanged across EEZoneNetworkHAL, carrying Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; detection parts and startup identity packets are protocol or configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "the EEZoneNetworkHAL Ethernet RX/TX and CAN FD TX/RX driver interface and zone routing table configuration, candidate";
      attribute :>> softwareContractMessage = "EECommandFrame (downlink command) and EENodeIdentityPacket (startup readback), candidate";
      attribute :>> softwareContractField = "unpacked EECommandFrame bytes unchanged; eeCarriedIdentityFrame at startup, exact";
      attribute :>> dataTypeAndUnit = "CAN FD payload bytes as built by the central computer; startup identity metadata carries no vehicle signal unit";
      attribute :>> timingQualityAndState = "one frame handed on per received command packet with no clock read; startup identity sent once before the first driving command";
      attribute :>> transformationRule = "EEZoneGatewayFirmware strips only the IEEE 1722 wrapper and repacks no command field or CRC (REQ-EE-007)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EEZoneGatewayFirmware and EEZoneNetworkHAL on the chosen testbed runtime and verify REQ-EE-004, REQ-EE-007 and REQ-EE-010; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEEConfigurationNamedByRole, gapEESwRuntimeNotSelected and gapEESwImplementationOpen";
    }
  }

  allocation eeSwActuationInputHalMapping : SystemToSoftwareSignalMappingCandidate
    allocate EEVehicleNetworkLogicalSystem::eeActuationEnd
    to eeVehicleNetworkSoftwareSystem.eeActuationSoftware.eeActuationControlFirmware {
    item <'MAP-EE-SW-ACTUATION-INPUT-HAL'> eeSwActuationInputHalMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Incoming CAN FD command frames and arrival timestamps from
       * EEActuationNetworkHAL into EEActuationControlFirmware on the zone CAN
       * FD bus or direct CAN FD link. This mapping also covers outbound
       * startup identity reporting before the first command.
       */
      attribute :>> semanticSource = "EECommandFrame arriving from EEActuationNetworkHAL with Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration; detection parts and startup EENodeIdentityFrame are protocol or configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "the EEActuationNetworkHAL dual-channel CAN FD receive/transmit and local vehicle-clock readback interface, candidate";
      attribute :>> softwareContractMessage = "EECommandFrame (inbound on zone bus or direct link) and EENodeIdentityFrame (outbound at startup), candidate";
      attribute :>> softwareContractField = "steeringAngle, acceleration, issueTime, sequenceCount, checkValue and arrival timestamp, exact";
      attribute :>> dataTypeAndUnit = "steeringAngle in degrees; acceleration in m/s²; issueTime and arrival time in seconds on the vehicle clock; sequenceCount uint32; checkValue CRC-32";
      attribute :>> timingQualityAndState = "arrival timestamp read via EEActuationNetworkHAL on each frame; valid only when age <= 100 ms; stop response latches after > 200 ms without a valid command";
      attribute :>> transformationRule = "EEActuationControlFirmware checks CRC-32 over received bytes, checks sequenceCount == referenceCount + 1 and age <= 100 ms, and discards invalid frames";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EEActuationControlFirmware validation state machine and EEActuationNetworkHAL drivers, then verify REQ-EE-006, REQ-EE-008 and REQ-EE-009; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEESwRuntimeNotSelected and gapEESwImplementationOpen";
    }
  }

  allocation eeSwActuationOutputHalMapping : SystemToSoftwareSignalMappingCandidate
    allocate EEVehicleNetworkLogicalSystem::eeActuationEnd
    to eeVehicleNetworkSoftwareSystem.eeActuationSoftware.eeActuationControlFirmware.eeSwActFwAppliedOut {
    item <'MAP-EE-SW-ACTUATION-OUTPUT-HAL'> eeSwActuationOutputHalMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Applied motion set-points handed from EEActuationControlFirmware
       * across EEActuationOutputHAL to smart low-level vehicle actuators
       * (owner decision of 2026-11-29). Typed by EESwActuatorMotionSetpoint
       * with the two DE4SDV_VSS_Extensions command signals and no vehicle
       * speed input (eeSensorDataOutOfScope).
       */
      attribute :>> semanticSource = "the applied steering angle and acceleration motion set-points typed by EESwActuatorMotionSetpoint with DE4SDV_VSS_Extensions signals Vehicle_ADAS_Driving_Command_SteeringAngle and Vehicle_ADAS_Driving_Command_Acceleration (or the 4 m/s² stop response)";
      attribute :>> softwareContractArtifact = "the EEActuationOutputHAL actuator motion set-point interface consumed by smart low-level steering, drive and brake actuators (testbed vehicle model on the bench), candidate";
      attribute :>> softwareContractMessage = "EESwActuatorMotionSetpoint, one applied motion set-point update per valid command or latched stop response, candidate";
      attribute :>> softwareContractField = "eeSwSteeringAngleSignal, eeSwAccelerationSignal (alongside inherited steeringAngle and acceleration), exact";
      attribute :>> dataTypeAndUnit = "eeSwSteeringAngleSignal in degrees (positive left); eeSwAccelerationSignal in m/s² (negative decelerate)";
      attribute :>> timingQualityAndState = "updated on arrival of each valid driving command; nothing before the first valid command; latched stop response (4 m/s² deceleration, held steering or 0°) from > 200 ms and <= 300 ms until run end";
      attribute :>> transformationRule = "direct motion set-point hand-off with no vehicle speed conversion needed inside INC-EE-001 (owner decision of 2026-11-29)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EEActuationOutputHAL binding to the testbed vehicle model and verify REQ-EE-006, REQ-EE-008 and REQ-EE-009; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEEBenchPlatform and gapEESwImplementationOpen";
    }
  }

  allocation eeSwIdentityReadbackMapping : SystemToSoftwareSignalMappingCandidate
    allocate EEVehicleNetworkLogicalSystem::eeIdentityRecorder
    to eeVehicleNetworkSoftwareSystem.eeCentralSoftware.eeNetworkIdentityRecorderService.eeSwRecReadyOut {
    item <'MAP-EE-SW-IDENTITY-READBACK'> eeSwIdentityReadbackMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Startup identity readback collection and readiness release by
       * EENetworkIdentityRecorderService on the central computer before the
       * first driving command is taken. This implements REQ-EE-010 (the
       * startup identity readback decision of 2026-11-29). Build and
       * configuration metadata plus local startup coordination, no vehicle
       * signal.
       */
      attribute :>> semanticSource = "the startup identity reports collected across EECentralNetworkHAL, the run network identity record file written on the central computer, and the EESwIdentityReady local readiness signal to EENetworkGatewayService: configuration and startup coordination metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "the EENetworkIdentityRecorderService startup readback collector, run identity file writer and local readiness gate to EENetworkGatewayService, candidate";
      attribute :>> softwareContractMessage = "EENodeIdentityPacket (backbone), EENodeIdentityFrame (direct link), run identity record file, and EESwIdentityReady, candidate";
      attribute :>> softwareContractField = "route, repository commit and source difference digest, configuration file SHA-256 hashes, external settings, and ready latch, exact";
      attribute :>> dataTypeAndUnit = "strings, hexadecimal SHA-256 digests and one boolean readiness event; no vehicle signal unit";
      attribute :>> timingQualityAndState = "once per run at startup, completing before EENetworkGatewayService accepts the first driving command";
      attribute :>> transformationRule = "merges central, actuation zone controller and actuation ECU identity records unchanged and releases EESwIdentityReady once the record file is flushed";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement EENetworkIdentityRecorderService and name the concrete configuration files before phase 10 verification of REQ-EE-010; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; gaps gapEEConfigurationNamedByRole and gapEESwImplementationOpen";
    }
  }

  /* ─── What this software realization settles on framing and E/E records ─── */

  comment eePhase8SwActuationEndSettled about gapEEActuationEnd
    /*
     * Settled in model (owner decision of 2026-11-29):
     * EEActuationControlFirmware hands applied (steeringAngle, acceleration)
     * motion set-points across local EEActuationOutputHAL directly to smart
     * low-level vehicle actuators (EESmartVehicleActuatorsContext), needing
     * no vehicle speed input inside INC-EE-001 (eeSensorDataOutOfScope stays
     * intact). The adapters of the driving benches stay unchanged. Runtime
     * evidence waits for phase 10.
     */

  comment eePhase8SwStackBoundarySettled about gapEEStackAndNetworkBoundary
    /*
     * Settled in model (owner decision of 2026-11-29): the central computer's
     * network side runs on the main-side OSPlatformLayer and EclipseSCORE
     * layers of DE4SDV_SDVPlatformStack above local EECentralNetworkHAL,
     * leaving the guest/hypervisor side and DE4SDV_SDVPlatformStack itself
     * untouched. The actuation zone controller and actuation ECU run on
     * MCU-class EEEmbeddedRuntimeLayer above their own local network and
     * actuator HALs. Selection of a concrete OS, RTOS or vehicle-target board
     * stays open (gapEESwRuntimeNotSelected).
     */

  comment eePhase8SwScoreSourcePlaced about asmEEScoreCommandSource
    /*
     * Placed in software, not observed: EEScoreCommandContext publishes
     * DrivingCommandEventPayload into EENetworkGatewayService at
     * eeSwGwScoreCmdIn on the central computer's Eclipse S-CORE path. The
     * readiness probe still tests first that the S-CORE path hands commands
     * into the gateway service.
     */

  comment eePhase8SwNodeSoftwareSettled about gapEENodeSoftwareOpen
    /*
     * Settled at architecture level by this package: the four software
     * elements (EENetworkIdentityRecorderService, EENetworkGatewayService,
     * EEZoneGatewayFirmware, EEActuationControlFirmware), their local
     * node-level HAL boundaries, VSS typing at the software ports, the
     * startup identity readback software flow (the startup identity readback
     * decision of 2026-11-29), the actuator motion set-point contract (owner
     * decision of 2026-11-29) and the four SoftwareToNodeAssignment
     * allocations to the imported compute nodes of
     * DE4SDV_EEArchitecturePhysicalEERealization are now declared. Concrete
     * source implementation and testbed execution stay open in
     * gapEESwImplementationOpen and gapEEBenchPlatform.
     */

  /* ─── Open gaps of the software realization ─── */

  item gapEESwRuntimeNotSelected : IncrementGap {
    doc /*
     * EECentralSoftwareStack references the generic main-side OSPlatformLayer
     * and EclipseSCORE layers, and EEZoneSoftwareStack and
     * EEActuationSoftwareStack use the abstract EEEmbeddedRuntimeLayer. No
     * concrete OS distribution, MCU RTOS or vehicle-target hardware board is
     * selected in phase 8. Runtime selection belongs to phase 9 variability
     * configuration and phase 10 testbed realization.
     *
     * At the baseline decision: deferred to a later increment. Phase 10
     * selects a Linux/Podman System 2 virtual-vehicle runtime only; concrete
     * System 1 OS distribution, MCU RTOS and vehicle-target hardware board
     * selection remain open.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item gapEESwImplementationOpen : IncrementGap {
    doc /*
     * This package defines the software elements, local HAL contracts, signal
     * mappings and compute-node assignments of INC-EE-001. No runnable
     * service, firmware binary, HAL driver implementation or configuration
     * file path exists yet (see also gapEEConfigurationNamedByRole and
     * gapEEBenchPlatform). Implementation and executed verdicts belong to
     * phase 10 after a readiness probe on the chosen software testbed.
     *
     * At the baseline decision: withdrawn because the premise no longer holds.
     * All four C++20 S-CORE node binaries, HAL adapters, campaign runner and
     * evaluators are implemented and executed at merged commit 95d63671
     * (EE-S2-20261129, 10/10 pass verdicts). The record stays so existing
     * phase 8, 9 and 10 references keep their subject.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }

  /* ─── Concerns and views of the software realization ─── */

  concern eeSoftwareStructureConcern : PhysicalStructureConcern {
    doc /*
     * System architects and software developers need the software elements,
     * execution layers and local node-level HAL boundaries on each active
     * vehicle compute node of INC-EE-001. Those active nodes are the central
     * computer network side, actuation zone controller and actuation ECU.
     * This view shows them without redeclaring the compute nodes of the E/E
     * realization.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view eeSoftwarePhysicalStructureView {
    viewpoint eeSwPhysicalStructureViewpoint : PhysicalStructureDefinitionViewpoint {
      frame eeSoftwareStructureConcern;
    }
    expose eeVehicleNetworkSoftwareSystem;
    expose eeVehicleNetworkSoftwareSystem::eeScoreCommandContext;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeSwCentralOS;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeSwCentralSCORE;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeCentralNetworkHAL;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkIdentityRecorderService;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkGatewayService;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeSwZoneRuntime;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneNetworkHAL;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneGatewayFirmware;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeSwActRuntime;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationNetworkHAL;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationOutputHAL;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationControlFirmware;
    expose eeVehicleNetworkSoftwareSystem::eeSmartVehicleActuatorsContext;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    render asTreeDiagram;
  }

  concern eeSoftwareLogicalMappingConcern : PhysicalLogicalMappingConcern {
    doc /*
     * System architects and verification engineers need each logical element
     * of phase 7 allocated to the software elements carrying it across the
     * three active compute nodes. EENetworkIdentityRecorderService carries
     * eeIdentityRecorder, EENetworkGatewayService and EEZoneGatewayFirmware
     * carry eeCommandCarrier, and EEActuationControlFirmware carries
     * eeActuationEnd. An allocation is a responsibility assignment, no
     * deployment or runtime claim.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  view eeSoftwarePhysicalLogicalMappingView : MVD::MatrixView {
    viewpoint eeSwPhysicalLogicalMappingViewpoint : PhysicalLogicalMappingViewpoint {
      frame eeSoftwareLogicalMappingConcern;
    }
    view :>> rowView {
      expose EEVehicleNetworkLogicalSystem::eeIdentityRecorder;
      expose EEVehicleNetworkLogicalSystem::eeCommandCarrier;
      expose EEVehicleNetworkLogicalSystem::eeActuationEnd;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkIdentityRecorderService;
      expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkGatewayService;
      expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneGatewayFirmware;
      expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationControlFirmware;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_EEArchitecturePhysicalSoftwareRealization::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  concern eeSoftwareExchangeConcern : PhysicalInternalExchangeConcern {
    doc /*
     * Systems engineers and software developers need the software and local
     * HAL exchange paths across the three active compute nodes. Driving
     * commands flow from the Eclipse S-CORE path through
     * EENetworkGatewayService, local network HALs, EEZoneGatewayFirmware and
     * EEActuationControlFirmware. They leave across EEActuationOutputHAL to
     * smart low-level actuators. Startup identity readback returns across
     * those HALs to EENetworkIdentityRecorderService before the first driving
     * command is taken.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view eeSoftwareExchangePathView {
    doc /*
     * Software and local node-level HAL exchange paths inside
     * eeVehicleNetworkSoftwareSystem (eeSoftwareExchangeConcern). They
     * include Eclipse S-CORE command ingress into EENetworkGatewayService and
     * the startup identity readiness gate from
     * EENetworkIdentityRecorderService. They also include both downlink
     * command routes across EECentralNetworkHAL, EEZoneNetworkHAL and
     * EEActuationNetworkHAL into EEActuationControlFirmware. Finally, they
     * include the motion set-point hand-off across EEActuationOutputHAL to
     * smart low-level vehicle actuators, plus startup identity readback
     * return paths. Each edge joins an out port to an in port of the same
     * typed item.
     */
    viewpoint eeSwExchangeViewpoint : PhysicalInternalExchangeViewpoint {
      frame eeSoftwareExchangeConcern;
    }
    expose eeVehicleNetworkSoftwareSystem;
    expose eeVehicleNetworkSoftwareSystem::eeScoreCommandContext;
    expose eeVehicleNetworkSoftwareSystem::eeScoreCommandContext::eeSwScoreSourceOut;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeSwCentralCmdIn;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeSwCentralBackboneOut;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeSwCentralDirectOut;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeSwCentralBackboneIdIn;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeSwCentralDirectIdIn;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeCentralNetworkHAL;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalBackboneTxIn;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalDirectTxIn;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalBackboneTxOut;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalDirectTxOut;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalBackboneIdRxIn;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalDirectIdRxIn;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalBackboneIdRxOut;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeCentralNetworkHAL::eeSwCentralHalDirectIdRxOut;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkIdentityRecorderService;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkIdentityRecorderService::eeSwRecBackboneIdIn;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkIdentityRecorderService::eeSwRecDirectIdIn;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkIdentityRecorderService::eeSwRecReadyOut;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkGatewayService;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkGatewayService::eeSwGwReadyIn;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkGatewayService::eeSwGwScoreCmdIn;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkGatewayService::eeSwGwBackboneTxOut;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeNetworkGatewayService::eeSwGwDirectTxOut;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeSwIdentityReadyGate;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeSwGatewayToBackboneHAL;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeSwGatewayToDirectHAL;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeSwBackboneIdFromHAL;
    expose eeVehicleNetworkSoftwareSystem::eeCentralSoftware::eeSwDirectIdFromHAL;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeSwZoneBackboneIn;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeSwZoneBusOut;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeSwZoneBusIdIn;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeSwZoneBackboneIdOut;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneNetworkHAL;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneNetworkHAL::eeSwZoneHalBackboneRxIn;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneNetworkHAL::eeSwZoneHalBackboneRxOut;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneNetworkHAL::eeSwZoneHalBusTxIn;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneNetworkHAL::eeSwZoneHalBusTxOut;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneNetworkHAL::eeSwZoneHalBusIdRxIn;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneNetworkHAL::eeSwZoneHalBusIdRxOut;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneNetworkHAL::eeSwZoneHalBackboneIdTxIn;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneNetworkHAL::eeSwZoneHalBackboneIdTxOut;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneGatewayFirmware;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneGatewayFirmware::eeSwZoneFwPacketIn;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneGatewayFirmware::eeSwZoneFwFrameOut;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneGatewayFirmware::eeSwZoneFwBusIdIn;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeZoneGatewayFirmware::eeSwZoneFwBackboneIdOut;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeSwZoneRxPacketFromHAL;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeSwZoneTxFrameToHAL;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeSwZoneRxIdFromHAL;
    expose eeVehicleNetworkSoftwareSystem::eeZoneSoftware::eeSwZoneTxIdToHAL;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeSwActZoneIn;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeSwActDirectIn;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeSwActZoneIdOut;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeSwActDirectIdOut;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeSwActSetpointOut;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationNetworkHAL;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalZoneRxIn;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalZoneRxOut;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalDirectRxIn;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalDirectRxOut;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalZoneIdTxIn;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalZoneIdTxOut;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalDirectIdTxIn;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationNetworkHAL::eeSwActHalDirectIdTxOut;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationOutputHAL;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationOutputHAL::eeSwActOutHalIn;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationOutputHAL::eeSwActOutHalOut;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationControlFirmware;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationControlFirmware::eeSwActFwZoneRxIn;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationControlFirmware::eeSwActFwDirectRxIn;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationControlFirmware::eeSwActFwZoneIdOut;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationControlFirmware::eeSwActFwDirectIdOut;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeActuationControlFirmware::eeSwActFwAppliedOut;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeSwActZoneFrameFromHAL;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeSwActDirectFrameFromHAL;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeSwActAppliedToOutputHAL;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeSwActZoneIdToHAL;
    expose eeVehicleNetworkSoftwareSystem::eeActuationSoftware::eeSwActDirectIdToHAL;
    expose eeVehicleNetworkSoftwareSystem::eeSmartVehicleActuatorsContext;
    expose eeVehicleNetworkSoftwareSystem::eeSmartVehicleActuatorsContext::eeSwActuatorTargetIn;
    expose eeVehicleNetworkSoftwareSystem::eeSwScoreEventToCentral;
    expose eeVehicleNetworkSoftwareSystem::eeSwBackbonePacketExchange;
    expose eeVehicleNetworkSoftwareSystem::eeSwZoneBusFrameExchange;
    expose eeVehicleNetworkSoftwareSystem::eeSwDirectLinkFrameExchange;
    expose eeVehicleNetworkSoftwareSystem::eeSwZoneBusIdReadback;
    expose eeVehicleNetworkSoftwareSystem::eeSwBackboneIdReadback;
    expose eeVehicleNetworkSoftwareSystem::eeSwDirectLinkIdReadback;
    expose eeVehicleNetworkSoftwareSystem::eeSwActuatorSetpointToVehicle;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::InterfaceUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    render asInterconnectionDiagram;
  }
}
