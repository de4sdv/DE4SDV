// Source: baseline/pre-mbple-consolidation-2026-12, packages/features/aebs/.
// Record: configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md.
// Bench only. Neither the host nor the simulator belongs to the vehicle model.
/*
 * INC-AEBS-008 simulation-only deployment of the INC-AEBS-007 Autoware
 * physical software realization. Textual bindings and flows are authoritative.
 *
 * Pinned sources:
 * - Autoware Universe f603d8759c92fb2f423f1544844e13086d79ad09
 * - Autoware Launch   f05c4b1f83e0b0e4a01ade34d5199bd5571873f1
 *
 * This remains the authoritative design/trace model, while INC-AEBS-009A retains
 * separate build, launch, and endpoint-readiness evidence. It makes no requirement
 * satisfaction, compliance, certification, production, real-vehicle, brake ECU,
 * actuator, or accepted-performance claim. S-CORE, a real vehicle interface,
 * autoware_raw_vehicle_cmd_converter, and vehicle hardware are absent.
 */
package DE4SDV_AEBSSimulationDeployment {
  // The conceptual baseline supplies VehicleTargetAEBSLogicalSystem and the conceptual
  // responsibility/item usages used as allocation sources below. Functional
  // semantics are reached through that accepted conceptual baseline; no direct
  // functional-package import is needed in this deployment model.
  private import DE4SDV_AEBSLogicalArchitecture::*;
  private import DE4SDV_AEBSPhysicalSoftwareRealization::*;
  private import DE4SDV_TraceVocabulary::PhysicalSoftwareRealization;
  private import DE4SDV_ROS2Types::*;
  private import DE4SDV_ExecutionEnvironments::EngineeringExecutionEnvironment;
  private import DE4SDV_ExecutionEnvironments::ExecutionRuntime;
  private import SAF_Viewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import SysideViews::**;
  private import Views::*;

  /* Physical exchange types. Adjacent stages are deliberately distinct. */
  item def AEBEmergencyStopDiagnosticStatus {
    doc /* Exact identity autonomous_emergency_braking: aeb_emergency_stop. */
  }
  item def AEBEmergencyStopDiagnosticArrayMessage :> DiagnosticArrayMessage {
    doc /*
     * diagnostic_msgs/msg/DiagnosticArray on /diagnostics containing the exact
     * DiagnosticStatus identity
     * autonomous_emergency_braking: aeb_emergency_stop.
     * This is neither EmergencyInterventionRequest nor a brake command.
     */
    item aebEmergencyStopStatus : AEBEmergencyStopDiagnosticStatus;
  }
  item def CommandModeAvailabilityMessage :> ROS2TopicMessage {
    doc /* Aggregator output; autonomous is unavailable while emergency stop remains available. */
  }
  item def OperationModeAvailabilityMessage :> ROS2TopicMessage {
    doc /* Converter output. emergency_stop denotes fallback availability, not the AEB trigger or current mode. */
  }
  item def OperationModeStateMessage :> ROS2TopicMessage {
    doc /* Shared schema used at distinct /api/operation_mode/state and /system/operation_mode/state endpoints. */
  }
  item def ControlModeReportMessage :> ROS2TopicMessage {
    doc /* /vehicle/status/control_mode; the simulator must report AUTONOMOUS. */
  }
  item def GearCommandMessage :> ROS2TopicMessage {
    doc /* autoware_vehicle_msgs/msg/GearCommand on the command-gate/MRM feedback topology. */
  }
  item def OperateMrmRequestMessage {
    doc /* tier4_system_msgs/srv/OperateMrm request selecting emergency stop. */
  }
  item def MrmStateMessage :> ROS2TopicMessage {
    doc /* MRM handler state on /system/fail_safe/mrm_state; consumed by the legacy gate. */
  }
  item def EmergencyStopOperatorStatusMessage :> ROS2TopicMessage {
    doc /* /system/mrm/emergency_stop/status availability/operating state returned to the MRM handler. */
  }
  item def ScenarioControlMessage :> ROS2TopicMessage;
  item def VectorMapInitializationMessage :> ROS2TopicMessage;
  item def InitialPoseMessage :> ROS2TopicMessage;
  item def PlannedTrajectoryMessage :> ROS2TopicMessage;
  item def EngageInitializationMessage :> ROS2TopicMessage;
  item def TfAndVehicleInfoConfiguration {
    doc /* Selected AEB TF transforms and vehicle-info parameters; not simulator odometry. */
  }
  item def OdometryFeedbackMessage :> ROS2TopicMessage;
  item def VelocityReportFeedbackMessage :> VelocityReportMessage;
  item def AccelerationFeedbackMessage :> ROS2TopicMessage;
  item def SteeringReportFeedbackMessage :> ROS2TopicMessage;
  item def ImuFeedbackMessage :> ImuMessage;
  item def VehicleStatusFeedbackMessage :> ROS2TopicMessage;
  item def SimulationEvidenceObservation {
    doc /* 009A endpoint observation; 009B/009C scenario acceptance is not evidence here. */
  }

  /*
   * Concrete topic roles specialize the imported ROS 2 protocol definitions.
   * Each port definition is a reusable directional contract: an Output port
   * produces its nested item and an Input port consumes it. Parts later type
   * concrete port usages with these definitions, and flows join compatible
   * producer and consumer usages. The nested item is the transported payload,
   * not another component. `redefines payload` specializes the generic ROS 2
   * payload role with the concrete message type.
   */
  port def DiagnosticIn :> ROS2TopicSubscription { in item diagnostics : AEBEmergencyStopDiagnosticArrayMessage redefines payload; }
  port def DiagnosticOut :> ROS2TopicPublication { out item diagnostics : AEBEmergencyStopDiagnosticArrayMessage redefines payload; }
  port def PointCloudInput :> ROS2TopicSubscription { in item pointCloud : PointCloud2Message redefines payload; }
  port def PointCloudOutput :> ROS2TopicPublication { out item pointCloud : PointCloud2Message redefines payload; }
  port def AutowareStateInput :> ROS2TopicSubscription { in item autowareState : AutowareStateMessage redefines payload; }
  port def AutowareStateOutput :> ROS2TopicPublication { out item autowareState : AutowareStateMessage redefines payload; }
  port def CommandAvailabilityIn :> ROS2TopicSubscription { in item availability : CommandModeAvailabilityMessage redefines payload; }
  port def CommandAvailabilityOut :> ROS2TopicPublication { out item availability : CommandModeAvailabilityMessage redefines payload; }
  port def OperationAvailabilityIn :> ROS2TopicSubscription { in item availability : OperationModeAvailabilityMessage redefines payload; }
  port def OperationAvailabilityOut :> ROS2TopicPublication { out item availability : OperationModeAvailabilityMessage redefines payload; }
  port def OperationModeStateIn :> ROS2TopicSubscription { in item operationMode : OperationModeStateMessage redefines payload; }
  port def OperationModeStateOut :> ROS2TopicPublication { out item operationMode : OperationModeStateMessage redefines payload; }
  port def ControlModeReportIn :> ROS2TopicSubscription { in item mode : ControlModeReportMessage redefines payload; }
  port def ControlModeReportOut :> ROS2TopicPublication { out item mode : ControlModeReportMessage redefines payload; }
  port def GearCommandIn :> ROS2TopicSubscription { in item gear : GearCommandMessage redefines payload; }
  port def GearCommandOut :> ROS2TopicPublication { out item gear : GearCommandMessage redefines payload; }
  /* OperateMrm is a service request, not a topic payload. */
  port def OperateMrmIn { in item request : OperateMrmRequestMessage; }
  port def OperateMrmOut { out item request : OperateMrmRequestMessage; }
  port def MrmStateIn :> ROS2TopicSubscription { in item mrmState : MrmStateMessage redefines payload; }
  port def MrmStateOut :> ROS2TopicPublication { out item mrmState : MrmStateMessage redefines payload; }
  port def EmergencyStopOperatorStatusIn :> ROS2TopicSubscription { in item status : EmergencyStopOperatorStatusMessage redefines payload; }
  port def EmergencyStopOperatorStatusOut :> ROS2TopicPublication { out item status : EmergencyStopOperatorStatusMessage redefines payload; }
  port def ControlCommandIn :> ROS2TopicSubscription { in item command : ControlCommandMessage redefines payload; }
  port def ControlCommandOut :> ROS2TopicPublication { out item command : ControlCommandMessage redefines payload; }
  port def ScenarioControlIn :> ROS2TopicSubscription { in item scenario : ScenarioControlMessage redefines payload; }
  port def ScenarioControlOut :> ROS2TopicPublication { out item scenario : ScenarioControlMessage redefines payload; }
  port def VectorMapInitializationIn :> ROS2TopicSubscription { in item map : VectorMapInitializationMessage redefines payload; }
  port def VectorMapInitializationOut :> ROS2TopicPublication { out item map : VectorMapInitializationMessage redefines payload; }
  port def InitialPoseIn :> ROS2TopicSubscription { in item pose : InitialPoseMessage redefines payload; }
  port def InitialPoseOut :> ROS2TopicPublication { out item pose : InitialPoseMessage redefines payload; }
  port def PlannedTrajectoryIn :> ROS2TopicSubscription { in item trajectory : PlannedTrajectoryMessage redefines payload; }
  port def PlannedTrajectoryOut :> ROS2TopicPublication { out item trajectory : PlannedTrajectoryMessage redefines payload; }
  port def EngageInitializationIn :> ROS2TopicSubscription { in item engage : EngageInitializationMessage redefines payload; }
  port def EngageInitializationOut :> ROS2TopicPublication { out item engage : EngageInitializationMessage redefines payload; }
  port def TfAndVehicleInfoIn { in item configuration : TfAndVehicleInfoConfiguration; }
  port def TfAndVehicleInfoOut { out item configuration : TfAndVehicleInfoConfiguration; }
  port def OdometryFeedbackIn :> ROS2TopicSubscription { in item odometry : OdometryFeedbackMessage redefines payload; }
  port def OdometryFeedbackOut :> ROS2TopicPublication { out item odometry : OdometryFeedbackMessage redefines payload; }
  port def VelocityFeedbackIn :> ROS2TopicSubscription { in item velocity : VelocityReportFeedbackMessage redefines payload; }
  port def VelocityFeedbackOut :> ROS2TopicPublication { out item velocity : VelocityReportFeedbackMessage redefines payload; }
  port def AccelerationFeedbackIn :> ROS2TopicSubscription { in item acceleration : AccelerationFeedbackMessage redefines payload; }
  port def AccelerationFeedbackOut :> ROS2TopicPublication { out item acceleration : AccelerationFeedbackMessage redefines payload; }
  port def SteeringFeedbackIn :> ROS2TopicSubscription { in item steering : SteeringReportFeedbackMessage redefines payload; }
  port def SteeringFeedbackOut :> ROS2TopicPublication { out item steering : SteeringReportFeedbackMessage redefines payload; }
  port def ImuFeedbackIn :> ROS2TopicSubscription { in item imu : ImuFeedbackMessage redefines payload; }
  port def ImuFeedbackOut :> ROS2TopicPublication { out item imu : ImuFeedbackMessage redefines payload; }
  port def VehicleStatusFeedbackIn :> ROS2TopicSubscription { in item status : VehicleStatusFeedbackMessage redefines payload; }
  port def VehicleStatusFeedbackOut :> ROS2TopicPublication { out item status : VehicleStatusFeedbackMessage redefines payload; }
  port def EvidenceObservationOut { out item observation : SimulationEvidenceObservation; }

  /* Source and configuration records are model artifacts, not executed proof. */
  part def PinnedAutowareUniverseSource {
    doc /* Autoware Universe commit f603d8759c92fb2f423f1544844e13086d79ad09. */
  }
  part def PinnedAutowareLaunchSource {
    doc /* Autoware Launch commit f05c4b1f83e0b0e4a01ade34d5199bd5571873f1. */
  }
  item def AEBParameterSelection {
    doc /*
     * use_predicted_trajectory: false (DEF-AEBS-PHY-001 blocked branch);
     * use_imu_path: true; use_pointcloud_data: true;
     * use_predicted_object_data: false; check_autoware_state: true.
     * DEF-AEBS-PHY-002 remains visible: the pinned launch odometry remap does
     * not correspond to an AEB-node subscriber.
     * BLK-AEBS-SIM-001: Direct node launch bypassed the wrapper remap for
     * INC-AEBS-009A only. Launch readiness does not establish physical behavior.
     */
  }
  item def DiagnosticGraphSelection {
    doc /*
     * Custom graph key is exactly
     * autonomous_emergency_braking: aeb_emergency_stop. The autonomous
     * unit includes this status; an active AEB status makes autonomous mode
     * unavailable. Emergency-stop availability remains independently available.
     * Timeout semantics mark the autonomous unit unavailable when the exact
     * diagnostic ceases to arrive for the configured interval. For this
     * diagnostic, only timeout and hysteresis are modeled; hysteresis controls
     * level recovery. No per-diagnostic latch behavior is claimed:
     * initial_latch_suppression is aggregator-wide startup behavior, not a latch
     * for this AEB diagnostic. Concrete timing remains review configuration;
     * 009A observed this exact identity on /diagnostics, but no diagnostic-caused
     * availability or MRM transition is claimed.
     * BLK-AEBS-SIM-002: The readiness run retained no independent proof of graph
     * parsing, graph output or causal diagnostic routing.
     * BLK-AEBS-SIM-003: Timeout and hysteresis remain provisional pending timing,
     * scheduling and fault-injection review.
     */
  }
  item def LegacyVehicleCommandGateSelection {
    doc /*
     * Selected pinned member: autoware_vehicle_cmd_gate, backed by
     * control/autoware_vehicle_cmd_gate/launch/vehicle_cmd_gate.launch.xml and
     * control/autoware_vehicle_cmd_gate/src/vehicle_cmd_gate.cpp at the pinned
     * Universe commit. It consumes both /system/fail_safe/mrm_state and
     * /system/emergency/control_cmd. With MRM emergency handling active, the MRM
     * state selects the emergency command; the control output remains
     * /control/command/control_cmd. The pinned vehicle_cmd_gate parameter file
     * retains use_emergency_handling: true, which is required for substitution.
     */
  }
  part def DeferredControlCommandGateAlternative {
    doc /*
     * autoware_control_command_gate is deferred. Enabling source 21 only makes
     * emergency_stop available; it does not select that source, and this planned
     * deployment has no source-selection owner. It is therefore not the selected
     * gate and carries no command-routing claim.
     * BLK-AEBS-SIM-004: The alternative requires an owner for the source-selection
     * service.
     */
  }
  part def ROS2ApplicationRuntime :> ExecutionRuntime {
    doc /* rclcpp, executor, RMW/DDS, TF, diagnostics, and message runtime internal to Autoware. */
  }

  /* System 1 candidate deployment roles. */
  part def DeployedAEBNode {
    doc /* Selected inputs are point cloud, velocity, IMU, /autoware/state, and TF/vehicle info; no AEB odometry input exists. */
    port pointCloudIn : PointCloudInput;
    port autowareStateIn : AutowareStateInput;
    port velocityIn : VelocityFeedbackIn;
    port imuIn : ImuFeedbackIn;
    port tfAndVehicleInfoIn : TfAndVehicleInfoIn;
    port diagnosticsOut : DiagnosticOut;
  }
  part def DiagnosticGraphAggregatorNode {
    port diagnosticsIn : DiagnosticIn;
    port commandAvailabilityOut : CommandAvailabilityOut;
  }
  part def CommandModeToOperationModeAvailabilityConverterNode {
    doc /* Converts availability schemas only; it does not provide current operation mode. */
    port commandAvailabilityIn : CommandAvailabilityIn;
    port operationAvailabilityOut : OperationAvailabilityOut;
  }
  part def MrmHandlerNode {
    port operationAvailabilityIn : OperationAvailabilityIn {
      doc /* /system/operation_mode/availability. */
    }
    port operationModeStateIn : OperationModeStateIn {
      doc /* /api/operation_mode/state must be AUTONOMOUS for this planned scenario. */
    }
    port controlModeIn : ControlModeReportIn {
      doc /* /vehicle/status/control_mode must be AUTONOMOUS for MRM transition. */
    }
    port kinematicStateIn : OdometryFeedbackIn {
      doc /* /localization/kinematic_state supports stopped-state evaluation. */
    }
    port gearIn : GearCommandIn {
      doc /* /control/command/gear_cmd. */
    }
    port emergencyStopStatusIn : EmergencyStopOperatorStatusIn {
      doc /* /system/mrm/emergency_stop/status must report available. */
    }
    port operateMrmOut : OperateMrmOut;
    port mrmStateOut : MrmStateOut;
    port emergencyGearOut : GearCommandOut {
      doc /* /system/emergency/gear_cmd. */
    }
  }
  part def EmergencyStopOperatorNode {
    port operateMrmIn : OperateMrmIn;
    port initialControlCommandIn : ControlCommandIn {
      doc /* /control/command/control_cmd provides the inspected initial command feedback. */
    }
    port emergencyControlCommandOut : ControlCommandOut {
      doc /* /system/emergency/control_cmd. */
    }
    port operatorStatusOut : EmergencyStopOperatorStatusOut;
  }
  part def LegacyVehicleCommandGateNode {
    port kinematicStateIn : OdometryFeedbackIn {
      doc /* /localization/kinematic_state. */
    }
    port accelerationIn : AccelerationFeedbackIn {
      doc /* /localization/acceleration. */
    }
    port steeringIn : SteeringFeedbackIn {
      doc /* /vehicle/status/steering_status. */
    }
    port operationModeStateIn : OperationModeStateIn {
      doc /* /system/operation_mode/state. */
    }
    port engageIn : EngageInitializationIn {
      doc /* /autoware/engage. */
    }
    port mrmStateIn : MrmStateIn;
    port emergencyControlCommandIn : ControlCommandIn;
    port emergencyGearIn : GearCommandIn {
      doc /* /system/emergency/gear_cmd. */
    }
    port gatedControlCommandOut : ControlCommandOut {
      doc /* /control/command/control_cmd. */
    }
    port gatedGearOut : GearCommandOut {
      doc /* /control/command/gear_cmd. */
    }
  }

  #PhysicalSoftwareRealization part def AEBSCandidateSoftwareRealization {
    doc /*
     * Simulation-only Autoware application deployment. ROS 2 is internal to
     * this application realization and is not the DE4SDV MiddlewareLayer.
     */
    part aeb : DeployedAEBNode;
    part aggregator : DiagnosticGraphAggregatorNode;
    part commandModeToOperationModeAvailabilityConverter : CommandModeToOperationModeAvailabilityConverterNode;
    part mrmHandler : MrmHandlerNode;
    part emergencyStopOperator : EmergencyStopOperatorNode;
    part legacyVehicleCommandGate : LegacyVehicleCommandGateNode;
    part runtime : ROS2ApplicationRuntime;
    ref part host : EngineeringExecutionEnvironment;
    item aebParameters : AEBParameterSelection;
    item diagnosticGraph : DiagnosticGraphSelection;
    item gateParameters : LegacyVehicleCommandGateSelection;

    port pointCloudIn : PointCloudInput;
    port autowareStateIn : AutowareStateInput;
    port velocityFeedbackIn : VelocityFeedbackIn;
    port imuFeedbackIn : ImuFeedbackIn;
    port tfAndVehicleInfoIn : TfAndVehicleInfoIn;
    // Deliberately separate operation-mode contracts: the MRM handler consumes
    // /api/operation_mode/state to reason about current-mode availability, while
    // the selected legacy vehicle gate consumes /system/operation_mode/state for
    // command arbitration. The harness must make both AUTONOMOUS, but their
    // owners, topics, and message contracts differ, so they are not bound or
    // collapsed into one port.
    port operationModeStateIn : OperationModeStateIn;
    port controlModeIn : ControlModeReportIn;
    port kinematicStateIn : OdometryFeedbackIn;
    port gateOperationModeStateIn : OperationModeStateIn;
    port gateKinematicStateIn : OdometryFeedbackIn;
    port gateAccelerationIn : AccelerationFeedbackIn;
    port gateSteeringIn : SteeringFeedbackIn;
    port gateEngageIn : EngageInitializationIn;
    port diagnosticsObservedOut : DiagnosticOut;
    port commandAvailabilityObservedOut : CommandAvailabilityOut;
    port operationAvailabilityObservedOut : OperationAvailabilityOut;
    port mrmRequestObservedOut : OperateMrmOut;
    port mrmStateObservedOut : MrmStateOut;
    port controlCommandOut : ControlCommandOut;
    port gearCommandOut : GearCommandOut;

    bind pointCloudIn = aeb.pointCloudIn;
    bind autowareStateIn = aeb.autowareStateIn;
    bind velocityFeedbackIn = aeb.velocityIn;
    bind imuFeedbackIn = aeb.imuIn;
    bind tfAndVehicleInfoIn = aeb.tfAndVehicleInfoIn;
    bind operationModeStateIn = mrmHandler.operationModeStateIn;
    bind controlModeIn = mrmHandler.controlModeIn;
    bind kinematicStateIn = mrmHandler.kinematicStateIn;
    bind gateOperationModeStateIn = legacyVehicleCommandGate.operationModeStateIn;
    bind gateKinematicStateIn = legacyVehicleCommandGate.kinematicStateIn;
    bind gateAccelerationIn = legacyVehicleCommandGate.accelerationIn;
    bind gateSteeringIn = legacyVehicleCommandGate.steeringIn;
    bind gateEngageIn = legacyVehicleCommandGate.engageIn;
    bind diagnosticsObservedOut = aeb.diagnosticsOut;
    bind commandAvailabilityObservedOut = aggregator.commandAvailabilityOut;
    bind operationAvailabilityObservedOut = commandModeToOperationModeAvailabilityConverter.operationAvailabilityOut;
    bind mrmRequestObservedOut = mrmHandler.operateMrmOut;
    bind mrmStateObservedOut = mrmHandler.mrmStateOut;
    bind controlCommandOut = legacyVehicleCommandGate.gatedControlCommandOut;
    bind gearCommandOut = legacyVehicleCommandGate.gatedGearOut;

    // Connections identify the participating ports. The flows below specify
    // the direction and payload on those paths, not a second transport.
    connection aebDiagnostics
      connect aeb.diagnosticsOut to aggregator.diagnosticsIn;
    connection commandAvailability
      connect aggregator.commandAvailabilityOut to commandModeToOperationModeAvailabilityConverter.commandAvailabilityIn;
    connection operationAvailability
      connect commandModeToOperationModeAvailabilityConverter.operationAvailabilityOut to mrmHandler.operationAvailabilityIn;
    connection stopRequest
      connect mrmHandler.operateMrmOut to emergencyStopOperator.operateMrmIn;
    connection operatorStatus
      connect emergencyStopOperator.operatorStatusOut to mrmHandler.emergencyStopStatusIn;
    connection maneuverState
      connect mrmHandler.mrmStateOut to legacyVehicleCommandGate.mrmStateIn;
    connection emergencyControl
      connect emergencyStopOperator.emergencyControlCommandOut to legacyVehicleCommandGate.emergencyControlCommandIn;
    connection emergencyGear
      connect mrmHandler.emergencyGearOut to legacyVehicleCommandGate.emergencyGearIn;
    connection gearFeedback
      connect legacyVehicleCommandGate.gatedGearOut to mrmHandler.gearIn;
    connection initialCommandFeedback
      connect legacyVehicleCommandGate.gatedControlCommandOut to emergencyStopOperator.initialControlCommandIn;

    flow from aeb.diagnosticsOut.diagnostics to aggregator.diagnosticsIn.diagnostics;
    flow from aggregator.commandAvailabilityOut.availability
      to commandModeToOperationModeAvailabilityConverter.commandAvailabilityIn.availability;
    flow from commandModeToOperationModeAvailabilityConverter.operationAvailabilityOut.availability
      to mrmHandler.operationAvailabilityIn.availability;
    flow from mrmHandler.operateMrmOut.request to emergencyStopOperator.operateMrmIn.request;
    flow from emergencyStopOperator.operatorStatusOut.status
      to mrmHandler.emergencyStopStatusIn.status;
    flow from mrmHandler.mrmStateOut.mrmState to legacyVehicleCommandGate.mrmStateIn.mrmState;
    flow from emergencyStopOperator.emergencyControlCommandOut.command
      to legacyVehicleCommandGate.emergencyControlCommandIn.command;
    flow from mrmHandler.emergencyGearOut.gear to legacyVehicleCommandGate.emergencyGearIn.gear;
    flow from legacyVehicleCommandGate.gatedGearOut.gear to mrmHandler.gearIn.gear;
    // Inspected feedback topology: the gate output is also the operator's initial command.
    flow from legacyVehicleCommandGate.gatedControlCommandOut.command
      to emergencyStopOperator.initialControlCommandIn.command;
  }

  /* System 2 is test infrastructure, not a member of the production system. */
  /* AEBReadinessInputs: introduced by INC-AEBS-009A. */
  part def AEBReadinessInputs {
    doc /*
     * Realized 009A readiness inputs: nominal fixture publications plus pinned
     * map/initialization inputs. The fixture establishes /autoware/state =
     * DRIVING, API operation mode = AUTONOMOUS for MRM, and system operation
     * mode = AUTONOMOUS for the legacy gate. No scenario control, planned
     * trajectory, obstacle injection, or acceptance behavior belongs here.
     */
    port pointCloudOut : PointCloudOutput;
    port autowareStateDrivingOut : AutowareStateOutput;
    port apiOperationModeAutonomousOut : OperationModeStateOut {
      doc /* /api/operation_mode/state. */
    }
    port systemOperationModeAutonomousOut : OperationModeStateOut {
      doc /* /system/operation_mode/state. */
    }
    port tfAndVehicleInfoOut : TfAndVehicleInfoOut;
    port vectorMapOut : VectorMapInitializationOut;
    port initialPoseOut : InitialPoseOut;
    port engageOut : EngageInitializationOut;
  }
  part def ScenarioController {
    doc /* Planned 009B/009C asset; not instantiated in the realized 009A composite. */
    port scenarioControlOut : ScenarioControlOut;
  }
  /* PlannedAEBScenarioHarness: introduced by INC-AEBS-009B/009C planning. */
  part def PlannedAEBScenarioHarness {
    doc /*
     * Planned scenario control, not evidence of trajectory initialization in 009A.
     * For simulator setup, load the intended map, set an initial pose, provide a
     * trajectory and complete the engage sequence.
     * Before 009B or 009C injects an AEB transition, establish and capture:
     * /autoware/state = DRIVING,
     * /api/operation_mode/state = AUTONOMOUS,
     * /system/operation_mode/state = AUTONOMOUS for the selected legacy gate,
     * /vehicle/status/control_mode = AUTONOMOUS.
     * Establish the first three through Autoware interfaces, not the simulator.
     * Also capture fresh odometry on /localization/kinematic_state and fresh
     * acceleration on /localization/acceleration before injection.
     * Capture the current steering report on /vehicle/status/steering_status and
     * current gear command on /control/command/gear_cmd before injection.
     * Confirm and capture available emergency operator status on
     * /system/mrm/emergency_stop/status before injection.
     */
    port scenarioControlIn : ScenarioControlIn;
    port plannedTrajectoryOut : PlannedTrajectoryOut;
  }
  /* PlannedAEBScenarioAssets: introduced by INC-AEBS-009B/009C planning. */
  part def PlannedAEBScenarioAssets {
    doc /* Future positive and negative/fault scenario assets; not realized by 009A. */
    part scenarioController : ScenarioController;
    part scenarioHarness : PlannedAEBScenarioHarness;
    flow from scenarioController.scenarioControlOut.scenario
      to scenarioHarness.scenarioControlIn.scenario;
  }
  part def SimplePlanningSimulatorTestDouble {
    doc /*
     * autoware_simple_planning_simulator. It is a vehicle-dynamics test double,
     * not a brake ECU, actuator, vehicle interface, or vehicle computer. It
     * provides odometry, control-mode, velocity, acceleration, steering, and
     * IMU, but does not publish /autoware/state, /api/operation_mode/state, or
     * /system/operation_mode/state.
     * BLK-AEBS-SIM-005: Readiness does not show diagnostic-driven MRM selection,
     * gate arbitration or a braking response. The partial INC-AEBS-009C observation
     * of the diagnostic-driven MRM and gate path applies only to the exact
     * replay-validated fixture. It does not establish a simulated braking response
     * or physical braking performance.
     */
    port ackermannControlCommandIn : ControlCommandIn {
      doc /* input/ackermann_control_command consumes /control/command/control_cmd. */
    }
    port gearCommandIn : GearCommandIn;
    port vectorMapIn : VectorMapInitializationIn;
    port initialPoseIn : InitialPoseIn;
    port plannedTrajectoryIn : PlannedTrajectoryIn;
    port engageIn : EngageInitializationIn;
    port odometryOut : OdometryFeedbackOut;
    port controlModeAutonomousOut : ControlModeReportOut;
    port velocityOut : VelocityFeedbackOut;
    port accelerationOut : AccelerationFeedbackOut;
    port steeringOut : SteeringFeedbackOut;
    port imuOut : ImuFeedbackOut;
    port vehicleStatusOut : VehicleStatusFeedbackOut;
  }
  part def SimulationEvidenceCollector {
    doc /* 009A endpoint observation only; scenario acceptance belongs to 009B/009C. */
    port diagnosticsIn : DiagnosticIn;
    port commandAvailabilityIn : CommandAvailabilityIn;
    port operationAvailabilityIn : OperationAvailabilityIn;
    port mrmRequestIn : OperateMrmIn;
    port mrmStateIn : MrmStateIn;
    port controlCommandIn : ControlCommandIn;
    port odometryIn : OdometryFeedbackIn;
    port controlModeIn : ControlModeReportIn;
    port velocityIn : VelocityFeedbackIn;
    port accelerationIn : AccelerationFeedbackIn;
    port steeringIn : SteeringFeedbackIn;
    port imuIn : ImuFeedbackIn;
    port vehicleStatusIn : VehicleStatusFeedbackIn;
    port observationOut : EvidenceObservationOut;
  }

  part def AEBSystem2SimulationAssets {
    doc /* Realized 009A readiness composition; planned 009B/009C assets are separate. */
    part readinessInputs : AEBReadinessInputs;
    part simulator : SimplePlanningSimulatorTestDouble;
    part evidenceCollector : SimulationEvidenceCollector;

    port pointCloudOut : PointCloudOutput;
    port autowareStateDrivingOut : AutowareStateOutput;
    port apiOperationModeAutonomousOut : OperationModeStateOut;
    port systemOperationModeAutonomousOut : OperationModeStateOut;
    port tfAndVehicleInfoOut : TfAndVehicleInfoOut;
    port engageOut : EngageInitializationOut;
    port controlCommandIn : ControlCommandIn;
    port controlCommandObservationIn : ControlCommandIn;
    port gearCommandIn : GearCommandIn;
    port diagnosticsIn : DiagnosticIn;
    port commandAvailabilityIn : CommandAvailabilityIn;
    port operationAvailabilityIn : OperationAvailabilityIn;
    port mrmRequestIn : OperateMrmIn;
    port mrmStateIn : MrmStateIn;
    port kinematicStateOut : OdometryFeedbackOut;
    port controlModeAutonomousOut : ControlModeReportOut;
    port velocityOut : VelocityFeedbackOut;
    port accelerationOut : AccelerationFeedbackOut;
    port steeringOut : SteeringFeedbackOut;
    port imuOut : ImuFeedbackOut;

    bind pointCloudOut = readinessInputs.pointCloudOut;
    bind autowareStateDrivingOut = readinessInputs.autowareStateDrivingOut;
    bind apiOperationModeAutonomousOut = readinessInputs.apiOperationModeAutonomousOut;
    bind systemOperationModeAutonomousOut = readinessInputs.systemOperationModeAutonomousOut;
    bind tfAndVehicleInfoOut = readinessInputs.tfAndVehicleInfoOut;
    bind engageOut = readinessInputs.engageOut;
    bind controlCommandIn = simulator.ackermannControlCommandIn;
    bind controlCommandObservationIn = evidenceCollector.controlCommandIn;
    bind gearCommandIn = simulator.gearCommandIn;
    bind diagnosticsIn = evidenceCollector.diagnosticsIn;
    bind commandAvailabilityIn = evidenceCollector.commandAvailabilityIn;
    bind operationAvailabilityIn = evidenceCollector.operationAvailabilityIn;
    bind mrmRequestIn = evidenceCollector.mrmRequestIn;
    bind mrmStateIn = evidenceCollector.mrmStateIn;
    bind kinematicStateOut = simulator.odometryOut;
    bind controlModeAutonomousOut = simulator.controlModeAutonomousOut;
    bind velocityOut = simulator.velocityOut;
    bind accelerationOut = simulator.accelerationOut;
    bind steeringOut = simulator.steeringOut;
    bind imuOut = simulator.imuOut;

    flow from readinessInputs.vectorMapOut.map to simulator.vectorMapIn.map;
    flow from readinessInputs.initialPoseOut.pose to simulator.initialPoseIn.pose;
    flow from readinessInputs.engageOut.engage to simulator.engageIn.engage;
    flow from simulator.odometryOut.odometry to evidenceCollector.odometryIn.odometry;
    flow from simulator.controlModeAutonomousOut.mode to evidenceCollector.controlModeIn.mode;
    flow from simulator.velocityOut.velocity to evidenceCollector.velocityIn.velocity;
    flow from simulator.accelerationOut.acceleration to evidenceCollector.accelerationIn.acceleration;
    flow from simulator.steeringOut.steering to evidenceCollector.steeringIn.steering;
    flow from simulator.imuOut.imu to evidenceCollector.imuIn.imu;
    flow from simulator.vehicleStatusOut.status to evidenceCollector.vehicleStatusIn.status;
  }

  part def AEBTwoSystemSimulationDeployment {
    doc /*
     * BLK-AEBS-SIM-006: Pinning the simulator does not validate field-level VSS
     * mappings. Each proposed transformation still needs execution and review
     * before acceptance.
     */
    part candidateVehicleSystem1 : AEBSCandidateSoftwareRealization;
    part simulationEvidenceSystem2 : AEBSystem2SimulationAssets;

    // Selected AEB inputs only: point cloud, velocity, IMU, /autoware/state, and TF/vehicle info.
    flow from simulationEvidenceSystem2.pointCloudOut.pointCloud
      to candidateVehicleSystem1.pointCloudIn.pointCloud;
    flow from simulationEvidenceSystem2.autowareStateDrivingOut.autowareState
      to candidateVehicleSystem1.autowareStateIn.autowareState;
    flow from simulationEvidenceSystem2.velocityOut.velocity
      to candidateVehicleSystem1.velocityFeedbackIn.velocity;
    flow from simulationEvidenceSystem2.imuOut.imu
      to candidateVehicleSystem1.imuFeedbackIn.imu;
    flow from simulationEvidenceSystem2.tfAndVehicleInfoOut.configuration
      to candidateVehicleSystem1.tfAndVehicleInfoIn.configuration;
    // MRM preconditions are independent of the availability conversion.
    flow from simulationEvidenceSystem2.apiOperationModeAutonomousOut.operationMode
      to candidateVehicleSystem1.operationModeStateIn.operationMode;
    flow from simulationEvidenceSystem2.systemOperationModeAutonomousOut.operationMode
      to candidateVehicleSystem1.gateOperationModeStateIn.operationMode;
    flow from simulationEvidenceSystem2.controlModeAutonomousOut.mode
      to candidateVehicleSystem1.controlModeIn.mode;
    flow from simulationEvidenceSystem2.kinematicStateOut.odometry
      to candidateVehicleSystem1.kinematicStateIn.odometry;
    // The selected legacy gate's source-backed filter and state dependencies.
    flow from simulationEvidenceSystem2.kinematicStateOut.odometry
      to candidateVehicleSystem1.gateKinematicStateIn.odometry;
    flow from simulationEvidenceSystem2.accelerationOut.acceleration
      to candidateVehicleSystem1.gateAccelerationIn.acceleration;
    flow from simulationEvidenceSystem2.steeringOut.steering
      to candidateVehicleSystem1.gateSteeringIn.steering;
    flow from simulationEvidenceSystem2.engageOut.engage
      to candidateVehicleSystem1.gateEngageIn.engage;
    // Exact legacy-gate/simulator command endpoints.
    flow from candidateVehicleSystem1.controlCommandOut.command
      to simulationEvidenceSystem2.controlCommandIn.command;
    flow from candidateVehicleSystem1.controlCommandOut.command
      to simulationEvidenceSystem2.controlCommandObservationIn.command;
    flow from candidateVehicleSystem1.gearCommandOut.gear
      to simulationEvidenceSystem2.gearCommandIn.gear;
    // Observation taps do not feed the emergency-control decision.
    flow from candidateVehicleSystem1.diagnosticsObservedOut.diagnostics
      to simulationEvidenceSystem2.diagnosticsIn.diagnostics;
    flow from candidateVehicleSystem1.commandAvailabilityObservedOut.availability
      to simulationEvidenceSystem2.commandAvailabilityIn.availability;
    flow from candidateVehicleSystem1.operationAvailabilityObservedOut.availability
      to simulationEvidenceSystem2.operationAvailabilityIn.availability;
    flow from candidateVehicleSystem1.mrmRequestObservedOut.request
      to simulationEvidenceSystem2.mrmRequestIn.request;
    flow from candidateVehicleSystem1.mrmStateObservedOut.mrmState
      to simulationEvidenceSystem2.mrmStateIn.mrmState;
  }

  part universeSource : PinnedAutowareUniverseSource;
  part launchSource : PinnedAutowareLaunchSource;
  part deployment : AEBTwoSystemSimulationDeployment;

  dependency deploymentTracesUniverse from deployment::candidateVehicleSystem1 to universeSource;
  dependency deploymentTracesLaunch from deployment to launchSource;

  /* P8_PLOM: conceptual responsibility to physical role only. */
  allocation def SimulationLogicalToPhysicalRealization;
  allocation stateAcquisitionToAEB : SimulationLogicalToPhysicalRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system.stateAcquisition to deployment.candidateVehicleSystem1.aeb;
  allocation interventionDecisionToAEB : SimulationLogicalToPhysicalRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system.interventionDecision to deployment.candidateVehicleSystem1.aeb;
  allocation emergencyCoordinationToAggregator : SimulationLogicalToPhysicalRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system.emergencyCoordination to deployment.candidateVehicleSystem1.aggregator;
  allocation emergencyCoordinationToAvailabilityConverter : SimulationLogicalToPhysicalRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system.emergencyCoordination to deployment.candidateVehicleSystem1.commandModeToOperationModeAvailabilityConverter;
  allocation emergencyCoordinationToMrmHandler : SimulationLogicalToPhysicalRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system.emergencyCoordination to deployment.candidateVehicleSystem1.mrmHandler;
  allocation emergencyCoordinationToOperator : SimulationLogicalToPhysicalRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system.emergencyCoordination to deployment.candidateVehicleSystem1.emergencyStopOperator;
  allocation emergencyCoordinationToLegacyVehicleGate : SimulationLogicalToPhysicalRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system.emergencyCoordination to deployment.candidateVehicleSystem1.legacyVehicleCommandGate;
  /* Proposed Physical Logical Item Mapping: logical to physical only. */
  allocation def LogicalToPhysicalItemRealization {
    doc /*
     * Semantic realization, not schema identity or proof of satisfaction.
     * Attribute-level VSS transformations, semantic-state rules, and gaps are
     * controlled in aebs-simulation-deployment/vss-simulation-realization.yaml.
     * They are not direct field allocations here: Vehicle.Speed requires unit
     * conversion, and simulator/message-schema revisions remain unpinned. A
     * direct allocation would falsely imply value and schema identity.
     */
  }
  allocation emergencyRequestToOperateMrm : LogicalToPhysicalItemRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system.emergencyInterventionRequestOut.emergencyInterventionRequest
      to deployment.candidateVehicleSystem1.mrmHandler.operateMrmOut.request;
  allocation emergencyRequestToLegacyGateControl : LogicalToPhysicalItemRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system.emergencyInterventionRequestOut.emergencyInterventionRequest
      to deployment.candidateVehicleSystem1.legacyVehicleCommandGate.emergencyControlCommandIn.command;

  allocation vehicleMotionToVelocityFeedback : LogicalToPhysicalItemRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system.vehicleMotionObservationIn.vehicleMotionState
      to deployment.candidateVehicleSystem1.velocityFeedbackIn.velocity;
  allocation vehicleMotionToKinematicFeedback : LogicalToPhysicalItemRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system.vehicleMotionObservationIn.vehicleMotionState
      to deployment.candidateVehicleSystem1.kinematicStateIn.odometry;


  part def ItemNonEquivalenceRecord;
  part diagnosticIsNotEmergencyRequestOrBrakeCommand : ItemNonEquivalenceRecord {
    doc /*
     * AEBEmergencyStopDiagnosticStatus in AEBEmergencyStopDiagnosticArrayMessage is an
     * observed diagnostic transport. It is not EmergencyInterventionRequest,
     * OperateMrmRequestMessage, ControlCommandMessage, or simulator actuation.
     */
  }
  part availabilityStagesAreNotMrmRequest : ItemNonEquivalenceRecord {
    doc /*
     * CommandModeAvailabilityMessage and OperationModeAvailabilityMessage are
     * separate mode-availability stages. OperationModeAvailability.emergency_stop
     * is fallback availability; neither availability item is current
     * OperationModeStateMessage nor an MRM request/state.
     */
  }
  part mrmRequestAndStateAreDistinct : ItemNonEquivalenceRecord {
    doc /*
     * OperateMrmRequestMessage, EmergencyStopOperatorStatusMessage, and the MRM
     * handler's MrmStateMessage are separate request, operator-status, and gate-selection items.
     */
  }

  part simulatorFeedbackIsObservation : ItemNonEquivalenceRecord {
    doc /* Odometry, velocity, acceleration, IMU, and vehicle status are distinct feedback items. */
  }

  /* SAF concerns and direction-neutral review views. */
  concern physicalContextConcern : PhysicalContextConcern { subject candidateSystem : AEBSCandidateSoftwareRealization; stakeholder systemsEngineer : SystemsEngineer; stakeholder reviewer : OpenSourceReviewer; }
  concern physicalContextExchangeConcern : PhysicalContextExchangeConcern {
    doc /*
     * The candidate vehicle deployment is System 1. The simulation and
     * evidence assets are external System 2 context elements across the
     * System 1 physical boundary.
     */
    subject candidateSystem : AEBSCandidateSoftwareRealization;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }
  concern physicalExchangeTypeConcern : PhysicalExchangeTypeConcern { subject twoSystemDeployment : AEBTwoSystemSimulationDeployment; stakeholder systemsEngineer : SystemsEngineer; stakeholder reviewer : OpenSourceReviewer; }
  concern physicalStructureConcern : PhysicalStructureConcern { subject twoSystemDeployment : AEBTwoSystemSimulationDeployment; stakeholder systemsEngineer : SystemsEngineer; stakeholder reviewer : OpenSourceReviewer; }
  concern physicalInternalExchangeConcern : PhysicalInternalExchangeConcern {
    doc /*
     * Which candidate ports carry the emergency request and the two feedback paths?
     * The context exchange view covers the separate System 2 crossings.
     */
    subject candidateSystem : AEBSCandidateSoftwareRealization;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }
  concern physicalInterfaceConcern : PhysicalInterfaceConcern { subject twoSystemDeployment : AEBTwoSystemSimulationDeployment; stakeholder systemsEngineer : SystemsEngineer; stakeholder reviewer : OpenSourceReviewer; }
  concern physicalLogicalMappingConcern : PhysicalLogicalMappingConcern { subject candidateSystem : AEBSCandidateSoftwareRealization; stakeholder systemsEngineer : SystemsEngineer; stakeholder reviewer : OpenSourceReviewer; }
  concern physicalLogicalItemMappingConcern : PhysicalLogicalItemMappingConcern { subject candidateSystem : AEBSCandidateSoftwareRealization; stakeholder systemsEngineer : SystemsEngineer; stakeholder reviewer : OpenSourceReviewer; }

  view aebsSimulationPhysicalContextView {
    viewpoint selected : PhysicalContextDefinitionViewpoint { frame physicalContextConcern; }
    doc /* System 1 is the candidate subject; sibling System 2 is external test infrastructure. */
    expose deployment::candidateVehicleSystem1;
    expose deployment::simulationEvidenceSystem2;
    render asTreeDiagram;
  }
  view aebsSimulationPhysicalContextExchangeView {
    viewpoint selected : PhysicalContextExchangeViewpoint { frame physicalContextExchangeConcern; }
    expose deployment::candidateVehicleSystem1;
    expose deployment::simulationEvidenceSystem2;
    expose deployment::candidateVehicleSystem1::*[istype SysML::PortUsage];
    expose deployment::simulationEvidenceSystem2::*[istype SysML::PortUsage];
    expose deployment::*[istype SysML::FlowUsage];
    attribute depth = -1;
    attribute showAnnotationRows = false;
    attribute maxCompartmentEntries = 0;
    render asInterconnectionDiagram;
  }
  view aebsSimulationPhysicalExchangeTypeView {
    viewpoint selected : PhysicalInterfaceDefinitionViewpoint { frame physicalExchangeTypeConcern; }
    expose DE4SDV_AEBSSimulationDeployment::*;
    render asTreeDiagram;
  }
  view aebsSimulationPhysicalStructureView {
    viewpoint selected : PhysicalStructureDefinitionViewpoint { frame physicalStructureConcern; }
    expose deployment;
    expose deployment::candidateVehicleSystem1::*;
    expose deployment::simulationEvidenceSystem2::*;
    filter not (@ SysML::BindingConnectorAsUsage);
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::ConnectionUsage);
    render asTreeDiagram;
  }

  view aebsSimulationPhysicalInternalExchangeView {
    viewpoint selected : PhysicalInternalExchangeViewpoint { frame physicalInternalExchangeConcern; }
    doc /* Inspect the ten port connections inside the candidate. The item flows define payload and direction.
     * The gate returns gear to the handler and the initial command to the stop operator. */
    expose deployment::candidateVehicleSystem1;
    expose deployment::candidateVehicleSystem1::aeb;
    expose deployment::candidateVehicleSystem1::aeb::diagnosticsOut;
    expose deployment::candidateVehicleSystem1::aggregator;
    expose deployment::candidateVehicleSystem1::aggregator::diagnosticsIn;
    expose deployment::candidateVehicleSystem1::aggregator::commandAvailabilityOut;
    expose deployment::candidateVehicleSystem1::commandModeToOperationModeAvailabilityConverter;
    expose deployment::candidateVehicleSystem1::commandModeToOperationModeAvailabilityConverter::commandAvailabilityIn;
    expose deployment::candidateVehicleSystem1::commandModeToOperationModeAvailabilityConverter::operationAvailabilityOut;
    expose deployment::candidateVehicleSystem1::mrmHandler;
    expose deployment::candidateVehicleSystem1::mrmHandler::operationAvailabilityIn;
    expose deployment::candidateVehicleSystem1::mrmHandler::operateMrmOut;
    expose deployment::candidateVehicleSystem1::mrmHandler::emergencyStopStatusIn;
    expose deployment::candidateVehicleSystem1::mrmHandler::mrmStateOut;
    expose deployment::candidateVehicleSystem1::mrmHandler::emergencyGearOut;
    expose deployment::candidateVehicleSystem1::mrmHandler::gearIn;
    expose deployment::candidateVehicleSystem1::emergencyStopOperator;
    expose deployment::candidateVehicleSystem1::emergencyStopOperator::operateMrmIn;
    expose deployment::candidateVehicleSystem1::emergencyStopOperator::operatorStatusOut;
    expose deployment::candidateVehicleSystem1::emergencyStopOperator::emergencyControlCommandOut;
    expose deployment::candidateVehicleSystem1::emergencyStopOperator::initialControlCommandIn;
    expose deployment::candidateVehicleSystem1::legacyVehicleCommandGate;
    expose deployment::candidateVehicleSystem1::legacyVehicleCommandGate::mrmStateIn;
    expose deployment::candidateVehicleSystem1::legacyVehicleCommandGate::emergencyControlCommandIn;
    expose deployment::candidateVehicleSystem1::legacyVehicleCommandGate::emergencyGearIn;
    expose deployment::candidateVehicleSystem1::legacyVehicleCommandGate::gatedGearOut;
    expose deployment::candidateVehicleSystem1::legacyVehicleCommandGate::gatedControlCommandOut;
    expose deployment::candidateVehicleSystem1::aebDiagnostics;
    expose deployment::candidateVehicleSystem1::commandAvailability;
    expose deployment::candidateVehicleSystem1::operationAvailability;
    expose deployment::candidateVehicleSystem1::stopRequest;
    expose deployment::candidateVehicleSystem1::operatorStatus;
    expose deployment::candidateVehicleSystem1::maneuverState;
    expose deployment::candidateVehicleSystem1::emergencyControl;
    expose deployment::candidateVehicleSystem1::emergencyGear;
    expose deployment::candidateVehicleSystem1::gearFeedback;
    expose deployment::candidateVehicleSystem1::initialCommandFeedback;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    filter not (@ SysML::FlowUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    attribute maxCompartmentEntries = 0;
    render asInterconnectionDiagram;
  }

  view aebsSimulationPhysicalInterfaceView {
    viewpoint selected : PhysicalInterfaceDefinitionViewpoint { frame physicalInterfaceConcern; }
    /*
     * Imported ROS 2 protocol definitions plus every concrete deployment port
     * definition. No deployment wildcard is admitted here: nodes, runtimes,
     * hosts, configuration records, simulator assets, and collectors belong in
     * structure/context views, not the interface-definition view.
     */
    expose ROS2TopicMessage; expose ROS2TopicSubscription; expose ROS2TopicPublication;
    expose ROS2PublishSubscribeTopicInterface;
    expose DiagnosticIn; expose DiagnosticOut;
    expose PointCloudInput; expose PointCloudOutput;
    expose AutowareStateInput; expose AutowareStateOutput;
    expose CommandAvailabilityIn; expose CommandAvailabilityOut;
    expose OperationAvailabilityIn; expose OperationAvailabilityOut;
    expose OperationModeStateIn; expose OperationModeStateOut;
    expose ControlModeReportIn; expose ControlModeReportOut;
    expose GearCommandIn; expose GearCommandOut;
    expose OperateMrmIn; expose OperateMrmOut;
    expose MrmStateIn; expose MrmStateOut;
    expose EmergencyStopOperatorStatusIn; expose EmergencyStopOperatorStatusOut;
    expose ControlCommandIn; expose ControlCommandOut;
    expose ScenarioControlIn; expose ScenarioControlOut;
    expose VectorMapInitializationIn; expose VectorMapInitializationOut;
    expose InitialPoseIn; expose InitialPoseOut;
    expose PlannedTrajectoryIn; expose PlannedTrajectoryOut;
    expose EngageInitializationIn; expose EngageInitializationOut;
    expose TfAndVehicleInfoIn; expose TfAndVehicleInfoOut;
    expose OdometryFeedbackIn; expose OdometryFeedbackOut;
    expose VelocityFeedbackIn; expose VelocityFeedbackOut;
    expose AccelerationFeedbackIn; expose AccelerationFeedbackOut;
    expose SteeringFeedbackIn; expose SteeringFeedbackOut;
    expose ImuFeedbackIn; expose ImuFeedbackOut;
    expose VehicleStatusFeedbackIn; expose VehicleStatusFeedbackOut;
    expose EvidenceObservationOut;
    render asTreeDiagram;
  }
  view aebsSimulationPhysicalLogicalMappingView : MVD::MatrixView {
    viewpoint selected : PhysicalLogicalMappingViewpoint { frame physicalLogicalMappingConcern; }
    view :>> rowView {
      expose system::stateAcquisition;
      expose system::interventionDecision;
      expose system::emergencyCoordination;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose deployment::candidateVehicleSystem1::aeb;
      expose deployment::candidateVehicleSystem1::aggregator;
      expose deployment::candidateVehicleSystem1::commandModeToOperationModeAvailabilityConverter;
      expose deployment::candidateVehicleSystem1::mrmHandler;
      expose deployment::candidateVehicleSystem1::emergencyStopOperator;
      expose deployment::candidateVehicleSystem1::legacyVehicleCommandGate;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_AEBSSimulationDeployment::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }
  view aebsSimulationPhysicalLogicalItemMappingView : MVD::MatrixView {
    viewpoint selected : PhysicalLogicalMappingViewpoint { frame physicalLogicalItemMappingConcern; }
    view :>> rowView {
      expose system::emergencyInterventionRequestOut::emergencyInterventionRequest;
      expose system::vehicleMotionObservationIn::vehicleMotionState;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose deployment::candidateVehicleSystem1::mrmHandler::operateMrmOut::request;
      expose deployment::candidateVehicleSystem1::legacyVehicleCommandGate::emergencyControlCommandIn::command;
      expose deployment::candidateVehicleSystem1::velocityFeedbackIn::velocity;
      expose deployment::candidateVehicleSystem1::kinematicStateIn::odometry;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_AEBSSimulationDeployment::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }
}
