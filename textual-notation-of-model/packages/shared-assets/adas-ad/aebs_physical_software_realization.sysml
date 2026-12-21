// Source: baseline/pre-mbple-consolidation-2026-12, packages/features/aebs/.
// Record: configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md.
// Preserve native allocations and gaps. Share the control message with the nominal coordinator.
/*
 * Vehicle-target AEBS: native software boundary.
 *
 * This package maps responsibilities from the
 * accepted technology-neutral AEBS logical architecture to Autoware software.
 * Runtime deployment, vehicle-platform integration, brake actuation, and
 * executable evidence lie outside the native source boundary.
 *
 * Pinned upstream source:
 * - repository: https://github.com/autowarefoundation/autoware_universe
 * - commit: f603d8759c92fb2f423f1544844e13086d79ad09
 * - package: control/autoware_autonomous_emergency_braking
 * - package version: 0.52.0
 * - license: Apache-2.0
 *
 * The pinned source contains two unresolved blockers recorded in the companion
 * YAML/Markdown control artifacts:
 * - predicted-trajectory path generation calls path.back() before the first
 *   element is inserted; that branch is not accepted as a realization;
 * - the launch file remaps an undeclared input_odometry argument although the
 *   current node has no odometry subscriber.
 *
 * This model makes no requirement satisfaction, compliance, certification,
 * production-readiness, real-vehicle, or brake-actuation claim.
 */

package DE4SDV_AEBSPhysicalSoftwareRealization {
  private import DE4SDV_AEBSLogicalArchitecture::*;
  private import DE4SDV_TraceVocabulary::PhysicalSoftwareRealization;
  private import DE4SDV_MethodProcess::SystemToSoftwareSignalMappingCandidate;
  private import DE4SDV_MethodProcess::LogicalToSoftwareSignalMappingRecord;
  private import DE4SDV_MethodProcess::SignalMappingDisposition;
  private import SAF_Viewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_ROS2Types::*;
  private import SysideViews::**;
  private import Views::*;

  // Candidate correspondences from pilots/aebs-functional-interfaces.yaml.
  // The trace runs from the physical candidate to each conceptual field it could encode.
  item def AEBSSignalCandidates {
    doc /* These fields identify signal candidates, not a message or deployed interface.
     * A shared candidate does not make two values equal.
     * The catalogue has no dedicated forward-collision warning literal.
     * Warning encoding and presentation remain open. */
    attribute vehicleSpeed : COVESA_VSS::SignalDefinitions::Vehicle_Speed;
    attribute longitudinalAcceleration : COVESA_VSS::SignalDefinitions::Vehicle_Acceleration_Longitudinal;
    attribute obstacleDistance : COVESA_VSS::SignalDefinitions::Vehicle_ADAS_ObstacleDetection_Distance;
    attribute obstacleTimeGap : COVESA_VSS::SignalDefinitions::Vehicle_ADAS_ObstacleDetection_TimeGap;
    attribute obstacleWarning : COVESA_VSS::SignalDefinitions::Vehicle_ADAS_ObstacleDetection_IsWarning;
    attribute obstacleWarningType : COVESA_VSS::SignalDefinitions::Vehicle_ADAS_ObstacleDetection_WarningType;
    attribute collisionRiskDetected : DE4SDV_VSS_Extensions::Vehicle_ADAS_AEBS_CollisionRisk_IsDetected;
    attribute driverWarningActive : DE4SDV_VSS_Extensions::Vehicle_ADAS_AEBS_DriverWarning_IsActive;
    attribute driverOverrideActive : DE4SDV_VSS_Extensions::Vehicle_ADAS_AEBS_DriverOverride_IsActive;
    attribute ebaEngaged : COVESA_VSS::SignalDefinitions::Vehicle_ADAS_EBA_IsEngaged;
    attribute brakeLightActive : COVESA_VSS::SignalDefinitions::Vehicle_Body_Lights_Brake_IsActive;
    attribute emergencyBrakingCommanded : DE4SDV_VSS_Extensions::Vehicle_ADAS_AEBS_EmergencyBraking_IsCommanded;
    attribute ebaError : COVESA_VSS::SignalDefinitions::Vehicle_ADAS_EBA_IsError;
    attribute absError : COVESA_VSS::SignalDefinitions::Vehicle_ADAS_ABS_IsError;
    attribute aebsError : DE4SDV_VSS_Extensions::Vehicle_ADAS_AEBS_IsError;
    attribute failureIndicationActive : DE4SDV_VSS_Extensions::Vehicle_ADAS_AEBS_FailureIndication_IsActive;
    attribute evidenceEventRecorded : DE4SDV_VSS_Extensions::Vehicle_ADAS_AEBS_EvidenceEvent_IsRecorded;
  }

  dependency vehicleSpeedCandidateForVehicleMotionState
    from AEBSSignalCandidates::vehicleSpeed
    to DE4SDV_AEBSFunctionalArchitecture::VehicleMotionState::vehicleSpeed;
  dependency longitudinalAccelerationCandidateForVehicleMotionState
    from AEBSSignalCandidates::longitudinalAcceleration
    to DE4SDV_AEBSFunctionalArchitecture::VehicleMotionState::longitudinalAcceleration;
  dependency obstacleDistanceCandidateForForwardTargetState
    from AEBSSignalCandidates::obstacleDistance
    to DE4SDV_AEBSFunctionalArchitecture::ForwardTargetState::obstacleDistance;
  dependency obstacleTimeGapCandidateForForwardTargetState
    from AEBSSignalCandidates::obstacleTimeGap
    to DE4SDV_AEBSFunctionalArchitecture::ForwardTargetState::obstacleTimeGap;
  dependency obstacleWarningCandidateForCollisionRiskAssessment
    from AEBSSignalCandidates::obstacleWarning
    to DE4SDV_AEBSFunctionalArchitecture::CollisionRiskAssessment::obstacleWarning;
  dependency obstacleWarningTypeCandidateForCollisionRiskAssessment
    from AEBSSignalCandidates::obstacleWarningType
    to DE4SDV_AEBSFunctionalArchitecture::CollisionRiskAssessment::obstacleWarningType;
  dependency collisionRiskDetectedCandidateForCollisionRiskAssessment
    from AEBSSignalCandidates::collisionRiskDetected
    to DE4SDV_AEBSFunctionalArchitecture::CollisionRiskAssessment::collisionRiskDetected;
  dependency obstacleWarningCandidateForDriverWarningRequest
    from AEBSSignalCandidates::obstacleWarning
    to DE4SDV_AEBSFunctionalArchitecture::DriverWarningRequest::obstacleWarning;
  dependency obstacleWarningTypeCandidateForDriverWarningRequest
    from AEBSSignalCandidates::obstacleWarningType
    to DE4SDV_AEBSFunctionalArchitecture::DriverWarningRequest::obstacleWarningType;
  dependency driverWarningActiveCandidateForDriverWarningRequest
    from AEBSSignalCandidates::driverWarningActive
    to DE4SDV_AEBSFunctionalArchitecture::DriverWarningRequest::driverWarningActive;
  dependency driverOverrideActiveCandidateForDriverOverrideInput
    from AEBSSignalCandidates::driverOverrideActive
    to DE4SDV_AEBSFunctionalArchitecture::DriverOverrideInput::driverOverrideActive;
  dependency driverOverrideActiveCandidateForDriverOverrideDecision
    from AEBSSignalCandidates::driverOverrideActive
    to DE4SDV_AEBSFunctionalArchitecture::DriverOverrideDecision::driverOverrideActive;
  dependency ebaEngagedCandidateForEmergencyBrakingCommand
    from AEBSSignalCandidates::ebaEngaged
    to DE4SDV_AEBSFunctionalArchitecture::EmergencyBrakingCommand::ebaEngaged;
  dependency brakeLightActiveCandidateForEmergencyBrakingCommand
    from AEBSSignalCandidates::brakeLightActive
    to DE4SDV_AEBSFunctionalArchitecture::EmergencyBrakingCommand::brakeLightActive;
  dependency emergencyBrakingCommandedCandidateForEmergencyBrakingCommand
    from AEBSSignalCandidates::emergencyBrakingCommanded
    to DE4SDV_AEBSFunctionalArchitecture::EmergencyBrakingCommand::emergencyBrakingCommanded;
  dependency ebaErrorCandidateForAEBSFailureStatus
    from AEBSSignalCandidates::ebaError
    to DE4SDV_AEBSFunctionalArchitecture::AEBSFailureStatus::ebaError;
  dependency absErrorCandidateForAEBSFailureStatus
    from AEBSSignalCandidates::absError
    to DE4SDV_AEBSFunctionalArchitecture::AEBSFailureStatus::absError;
  dependency aebsErrorCandidateForAEBSFailureStatus
    from AEBSSignalCandidates::aebsError
    to DE4SDV_AEBSFunctionalArchitecture::AEBSFailureStatus::aebsError;
  dependency failureIndicationActiveCandidateForFailureIndicationRequest
    from AEBSSignalCandidates::failureIndicationActive
    to DE4SDV_AEBSFunctionalArchitecture::FailureIndicationRequest::failureIndicationActive;
  dependency evidenceEventRecordedCandidateForAEBSEvidenceEvent
    from AEBSSignalCandidates::evidenceEventRecorded
    to DE4SDV_AEBSFunctionalArchitecture::AEBSEvidenceEvent::evidenceEventRecorded;

  /* ──────────────────────────────────────────
   * Concrete Autoware ROS 2 message definitions
   * ────────────────────────────────────────── */

  item def ControlCommandMessage :> ROS2TopicMessage {
    doc /* autoware_control_msgs/msg/Control; a physical control message, not DiagnosticArray. */
  }

  item def PointCloud2Message :> ROS2TopicMessage {
    doc /* ROS 2 sensor_msgs/msg/PointCloud2. */
  }

  item def VelocityReportMessage :> ROS2TopicMessage {
    doc /* ROS 2 autoware_vehicle_msgs/msg/VelocityReport.
     * The attribute is the candidate semantic projection, not an extra wire field. */
    attribute vehicleSpeed : COVESA_VSS::SignalDefinitions::Vehicle_Speed;
  }

  item def ImuMessage :> ROS2TopicMessage {
    doc /* ROS 2 sensor_msgs/msg/Imu. */
  }

  item def TrajectoryMessage :> ROS2TopicMessage {
    doc /* ROS 2 autoware_planning_msgs/msg/Trajectory. */
  }

  item def PredictedObjectsMessage :> ROS2TopicMessage {
    doc /* ROS 2 autoware_perception_msgs/msg/PredictedObjects. */
  }

  item def AutowareStateMessage :> ROS2TopicMessage {
    doc /* ROS 2 autoware_system_msgs/msg/AutowareState. */
  }

  item def DiagnosticArrayMessage :> ROS2TopicMessage {
    doc /*
     * ROS 2 diagnostic_msgs/msg/DiagnosticArray transport used by
     * diagnostic_updater. The AEB task name is aeb_emergency_stop.
     */
  }

  item def MetricArrayMessage :> ROS2TopicMessage {
    doc /* ROS 2 tier4_metric_msgs/msg/MetricArray. */
  }

  item def DebugPointCloudMessage :> ROS2TopicMessage {
    doc /* ROS 2 sensor_msgs/msg/PointCloud2 debug output. */
  }

  item def MarkerArrayMessage :> ROS2TopicMessage {
    doc /* ROS 2 visualization_msgs/msg/MarkerArray. */
  }

  item def Float32StampedMessage :> ROS2TopicMessage {
    doc /* ROS 2 tier4_debug_msgs/msg/Float32Stamped. */
  }

  item def ProcessingTimeDetailMessage :> ROS2TopicMessage {
    doc /* ROS 2 autoware_utils/ProcessingTimeDetail debug output. */
  }

  /*
   * Reusable ROS 2 topic protocol roles. Concrete message-specific port
   * definitions specialize these roles. The interface captures publish/
   * subscribe compatibility without selecting an RMW/DDS implementation.
   */
  interface def ROS2PublishSubscribeTopicInterface {
    doc /*
     * Application-level ROS 2 topic protocol. The publisher and subscriber
     * roles are compatible through a common topic and a matching concrete
     * message type; QoS and RMW/DDS selection are deferred.
     */
    end publisher : ROS2TopicPublication;
    end subscriber : ROS2TopicSubscription;
    flow of ROS2TopicMessage from publisher.payload to subscriber.payload;
  }

  port def PointCloud2Subscription :> ROS2TopicSubscription {
    in item pointCloud : PointCloud2Message redefines payload;
  }

  port def VelocityReportSubscription :> ROS2TopicSubscription {
    in item velocityReport : VelocityReportMessage redefines payload;
  }

  port def ImuSubscription :> ROS2TopicSubscription {
    in item imu : ImuMessage redefines payload;
  }

  port def TrajectorySubscription :> ROS2TopicSubscription {
    in item trajectory : TrajectoryMessage redefines payload;
  }

  port def PredictedObjectsSubscription :> ROS2TopicSubscription {
    in item predictedObjects : PredictedObjectsMessage redefines payload;
  }

  port def AutowareStateSubscription :> ROS2TopicSubscription {
    in item autowareState : AutowareStateMessage redefines payload;
  }

  port def DiagnosticPublication :> ROS2TopicPublication {
    out item diagnostics : DiagnosticArrayMessage redefines payload;
  }

  port def MetricPublication :> ROS2TopicPublication {
    out item metrics : MetricArrayMessage redefines payload;
  }

  port def DebugPointCloudPublication :> ROS2TopicPublication {
    out item debugPointCloud : DebugPointCloudMessage redefines payload;
  }

  port def MarkerPublication :> ROS2TopicPublication {
    out item markers : MarkerArrayMessage redefines payload;
  }

  port def DebugDistancePublication :> ROS2TopicPublication {
    out item rssDistance : Float32StampedMessage redefines payload;
  }

  port def ProcessingTimePublication :> ROS2TopicPublication {
    out item processingTime : ProcessingTimeDetailMessage redefines payload;
  }

  /* ──────────────────────────────────────────
   * Source-backed physical software elements
   * ────────────────────────────────────────── */

  part def AutowareAEBSourceArtifact {
    doc /*
     * Build/source artifact at
     * control/autoware_autonomous_emergency_braking, version 0.52.0, pinned to
     * Autoware Universe commit f603d8759c92fb2f423f1544844e13086d79ad09.
     * BLK-AEBS-PHY-002: DEF-AEBS-PHY-002 blocks acceptance of the pinned launch
     * XML. Correct or remove the undeclared odometry remap, review the interface
     * and execute launch validation. Direct launch bypasses the stale remap without
     * repairing it.
     */
  }

  part def AutowareAutonomousEmergencyBrakingNode {
    doc /*
     * Concrete rclcpp node class AEB from include/autoware/
     * autonomous_emergency_braking/node.hpp and src/node.cpp.
     *
     * Source-backed behavior includes input polling/transformation, IMU and
     * control-trajectory path branches, and target extraction from point clouds
     * or predicted objects. It also includes RSS-distance collision checking and
     * an ERROR-level diagnostic when collision state is active. Branch
     * acceptance and conceptual coverage are represented separately below.
     * BLK-AEBS-PHY-001: The upstream default enables predicted trajectories.
     * DEF-AEBS-PHY-001 blocks this branch until an upstream fix or reviewed patch
     * and executed tests establish a usable branch.
     */

    port pointCloudIn : PointCloud2Subscription {
      doc /* ~/input/pointcloud; default /perception/obstacle_segmentation/pointcloud. */
    }
    port velocityIn : VelocityReportSubscription {
      doc /* ~/input/velocity; default /vehicle/status/velocity_status. */
    }
    port imuIn : ImuSubscription {
      doc /* ~/input/imu; default /sensing/imu/imu_data. */
    }
    port predictedTrajectoryIn : TrajectorySubscription {
      doc /*
       * ~/input/predicted_trajectory; default /control/trajectory_follower/
       * lateral/predicted_trajectory. Blocked at the pinned source revision.
       */
    }
    port predictedObjectsIn : PredictedObjectsSubscription {
      doc /* ~/input/objects; default /perception/object_recognition/objects. */
    }
    port autowareStateIn : AutowareStateSubscription {
      doc /* Absolute topic /autoware/state. */
    }

    port diagnosticsOut : DiagnosticPublication {
      doc /* /diagnostics via diagnostic_updater task aeb_emergency_stop. */
    }
    port metricsOut : MetricPublication {
      doc /* ~/metrics. */
    }
    port debugPointCloudOut : DebugPointCloudPublication {
      doc /* ~/debug/obstacle_pointcloud. */
    }
    port debugMarkersOut : MarkerPublication {
      doc /* ~/debug/markers. */
    }
    port virtualWallOut : MarkerPublication {
      doc /* ~/virtual_wall. */
    }
    port rssDistanceOut : DebugDistancePublication {
      doc /* ~/debug/rss_distance. */
    }
    port processingTimeOut : ProcessingTimePublication {
      doc /* ~/debug/processing_time_detail_ms. */
    }
  }

  part def RequiredROS2ApplicationRuntimeBoundary {
    doc /*
     * Required rclcpp, executor, RMW/DDS, TF, diagnostic_updater, message, and
     * process-lifecycle environment. Concrete runtime and deployment choices
     * belong in a deployment model.
     */
  }

  part def RequiredDriverWarningProviderBoundary {
    doc /*
     * Required physical HMI/warning realization. The pinned Autoware AEB node
     * does not realize DriverWarningManagement. The proposed realization is a
     * separate HMI warning adapter. This adapter consumes a typed AEBS warning
     * request produced before emergency intervention and presents the selected
     * visual, audible, or haptic warning. Do not derive this warning from the
     * AEB ERROR diagnostic. That diagnostic reports emergency-stop activation
     * and is too late and too coarse to represent the warning contract. A typed
     * warning output or upstream AEB extension remains required.
     */
  }

  part def RequiredDiagnosticFailureBridgeBoundary {
    doc /*
     * Required bridge from the AEB ERROR diagnostic to the failure-state or
     * operation-mode input expected by an emergency Minimum Risk Manoeuvre
     * (MRM) handler. The pinned
     * diagnostic graph aggregator is a candidate mechanism, but no active
     * repository configuration routing aeb_emergency_stop into MRM selection
     * was verified for INC-AEBS-007.
     * BLK-AEBS-PHY-003: The diagnostic is neither EmergencyInterventionRequest nor
     * evidence of AEBS failure. Do not wire it directly to an actuator. Emergency
     * intervention or braking requires downstream allocation and executed
     * end-to-end evidence beyond source inspection (INC-AEBS-008/009).
     */
  }

  part def RequiredEmergencyMRMHandlerBoundary {
    doc /*
     * Required emergency Minimum Risk Manoeuvre (MRM) state owner. Autoware's
     * pinned mrm_handler consumes
     * OperationModeAvailability and MRM status inputs, not the AEB diagnostic
     * directly. No concrete provider or accepted route is selected here.
     */
  }

  part def RequiredVehicleCommandGateBoundary {
    doc /*
     * Required downstream arbitration and safety gate. The pinned AEB node does
     * not publish a vehicle actuation command.
     */
  }

  part def RequiredVehicleInterfaceBoundary {
    doc /* Required adapter from gated vehicle command to the selected vehicle platform. */
  }

  part def RequiredBrakeECUAndActuatorBoundary {
    doc /* Required brake-controller and physical actuator boundary. It is not part of the simulator. */
  }

  part def RequiredHealthSupervisorBoundary {
    doc /*
     * Required owner of explicit AEBS valid/degraded/unavailable state and
     * failure indication. Input waiting/logging in the pinned node is not a
     * complete realization of that conceptual responsibility.
     */
  }

  part def RequiredEvidenceServiceBoundary {
    doc /*
     * Required recorder/collector for accepted AEBS evidence. Diagnostics,
     * metrics, markers, and timing debug outputs are observable source data but
     * do not by themselves implement evidence retention or acceptance.
     */
  }

  #PhysicalSoftwareRealization part def VehicleTargetAEBSSoftwareRealization {
    doc /*
     * Native software boundary. Only the Autoware source artifact
     * and AEB node are selected realizations. Runtime, HMI, emergency handling,
     * vehicle control, actuation, health, and evidence services remain external
     * required boundaries for later increments.
     * BLK-AEBS-PHY-004: Allocate, implement and verify every outstanding logical
     * responsibility before claiming complete realization. The node alone lacks
     * full warning, override, operating-context, degradation, retention and
     * evidence coverage.
     */

    ref part sourceArtifact : AutowareAEBSourceArtifact;
    part aebNode : AutowareAutonomousEmergencyBrakingNode;

    // These are the public ports of the selected physical-software boundary.
    // The bindings below delegate each public port to the matching endpoint on
    // the contained AEB node. A bind is equality/delegation, not another ROS
    // topic flow: it lets external connections use this boundary without
    // bypassing the internal node. Ports are declared first so both bound usages
    // exist before the delegation relationships are stated.
    port pointCloudIn : PointCloud2Subscription;
    port velocityIn : VelocityReportSubscription;
    port imuIn : ImuSubscription;
    port predictedTrajectoryIn : TrajectorySubscription;
    port predictedObjectsIn : PredictedObjectsSubscription;
    port autowareStateIn : AutowareStateSubscription;
    port diagnosticsOut : DiagnosticPublication;
    port metricsOut : MetricPublication;
    port debugPointCloudOut : DebugPointCloudPublication;
    port debugMarkersOut : MarkerPublication;
    port virtualWallOut : MarkerPublication;
    port rssDistanceOut : DebugDistancePublication;
    port processingTimeOut : ProcessingTimePublication;

    bind pointCloudIn = aebNode.pointCloudIn;
    bind velocityIn = aebNode.velocityIn;
    bind imuIn = aebNode.imuIn;
    bind predictedTrajectoryIn = aebNode.predictedTrajectoryIn;
    bind predictedObjectsIn = aebNode.predictedObjectsIn;
    bind autowareStateIn = aebNode.autowareStateIn;
    bind diagnosticsOut = aebNode.diagnosticsOut;
    bind metricsOut = aebNode.metricsOut;
    bind debugPointCloudOut = aebNode.debugPointCloudOut;
    bind debugMarkersOut = aebNode.debugMarkersOut;
    bind virtualWallOut = aebNode.virtualWallOut;
    bind rssDistanceOut = aebNode.rssDistanceOut;
    bind processingTimeOut = aebNode.processingTimeOut;
  }

  part physicalSoftware : VehicleTargetAEBSSoftwareRealization;
  part requiredRuntime : RequiredROS2ApplicationRuntimeBoundary;
  part requiredWarningProvider : RequiredDriverWarningProviderBoundary;
  part requiredDiagnosticBridge : RequiredDiagnosticFailureBridgeBoundary;
  part requiredEmergencyHandler : RequiredEmergencyMRMHandlerBoundary;
  part requiredCommandGate : RequiredVehicleCommandGateBoundary;
  part requiredVehicleInterface : RequiredVehicleInterfaceBoundary;
  part requiredBrakeActuation : RequiredBrakeECUAndActuatorBoundary;
  part requiredHealthSupervisor : RequiredHealthSupervisorBoundary;
  part requiredEvidenceService : RequiredEvidenceServiceBoundary;

  /* ──────────────────────────────────────────
   * Logical-to-physical realization coverage
   * ──────────────────────────────────────────
   *
   * Native SysML allocation follows the logical-responsibility-to-physical-
   * realization pattern used by the authoritative Allocation validation
   * example. SAF P8_PLOM asks which physical role implements each logical role;
   * it does not require reversing native allocation semantics.
   */

  allocation def AvailableLogicalToPhysicalSoftwareRealization {
    doc /*
     * At the pinned source and selected configuration, inspected source behavior
     * exists for the mapped conceptual responsibility. Typing an allocation with
     * this definition lets the SAF physical-logical mapping view distinguish a
     * source-available candidate from a partial or missing realization. It does
     * not imply complete requirement satisfaction, scenario evidence, runtime
     * execution, or acceptance.
     */
  }

  allocation def PartialLogicalToPhysicalSoftwareRealization {
    doc /*
     * Inspected source behavior covers only part of the mapped logical
     * responsibility. The allocation is retained because the physical element
     * genuinely contributes, while the companion control artifacts identify the
     * uncovered obligations. This prevents both false full-coverage claims and
     * loss of useful traceability.
     */
  }

  allocation stateAcquisitionPartial : PartialLogicalToPhysicalSoftwareRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system::stateAcquisition
    to physicalSoftware.aebNode;

  allocation egoPathPredictionPartial : PartialLogicalToPhysicalSoftwareRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system::egoPathPrediction
    to physicalSoftware.aebNode;

  allocation targetProcessingAvailable : AvailableLogicalToPhysicalSoftwareRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system::targetProcessing
    to physicalSoftware.aebNode;

  allocation collisionRiskEvaluationAvailable : AvailableLogicalToPhysicalSoftwareRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system::collisionRiskEvaluation
    to physicalSoftware.aebNode;

  allocation interventionDecisionPartial : PartialLogicalToPhysicalSoftwareRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system::interventionDecision
    to physicalSoftware.aebNode;

  allocation healthSupervisionPartial : PartialLogicalToPhysicalSoftwareRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system::healthSupervision
    to physicalSoftware.aebNode;

  allocation evidenceRecordingPartial : PartialLogicalToPhysicalSoftwareRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system::evidenceRecording
    to physicalSoftware.aebNode;

  // These mappings relate logical responsibilities to individual message ports.
  // They do not add component allocations. Private topic names precede launch remapping.

  allocation pointCloudInNativeMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::targetProcessing to physicalSoftware.aebNode.pointCloudIn {
    item <'MAP-AEBS-NATIVE-CLOUD'> pointCloudInRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Spatial samples before target selection, not a scalar VSS object distance.";
      attribute :>> softwareContractArtifact = "~/input/pointcloud";
      attribute :>> softwareContractMessage = "sensor_msgs/msg/PointCloud2";
      attribute :>> softwareContractField = "fields, data and header";
      attribute :>> dataTypeAndUnit = "PointCloud2 binary layout and frame metadata";
      attribute :>> timingQualityAndState = "Only with use_pointcloud_data. Freshness limits remain open.";
      attribute :>> transformationRule = "Cluster and filter against the path. Do not equate an individual return with a target.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Check frame transforms, input age and cluster relevance.";
      attribute :>> evidenceOrGap = "Source contract: methodologies/sysmod-sysmlv2/pilots/aebs-physical-software-realization.yaml. No field-level runtime acceptance.";
    }
  }

  allocation velocityInNativeMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::stateAcquisition to physicalSoftware.aebNode.velocityIn {
    item <'MAP-AEBS-NATIVE-VELOCITY'> velocityInRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Vehicle speed candidate from the signed longitudinal velocity.";
      attribute :>> softwareContractArtifact = "~/input/velocity";
      attribute :>> softwareContractMessage = "autoware_vehicle_msgs/msg/VelocityReport";
      attribute :>> softwareContractField = "longitudinal_velocity";
      attribute :>> dataTypeAndUnit = "float32 in m/s to Vehicle.Speed in km/h";
      attribute :>> timingQualityAndState = "Polled velocity. The source field is known, but the unit transform has not run.";
      attribute :>> transformationRule = "VSS-SIM-AEBS-001: vss_value = ros_value * 3.6. Check reverse travel before applying a speed convention.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Compare converted samples with simulator velocity and confirm sign handling.";
      attribute :>> evidenceOrGap = "Source contract: methodologies/sysmod-sysmlv2/pilots/aebs-physical-software-realization.yaml. No field-level runtime acceptance.";
    }
  }

  allocation imuInNativeMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::egoPathPrediction to physicalSoftware.aebNode.imuIn {
    item <'MAP-AEBS-NATIVE-IMU'> imuInRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Inertial observation for path estimation, not a scalar VSS prediction.";
      attribute :>> softwareContractArtifact = "~/input/imu";
      attribute :>> softwareContractMessage = "sensor_msgs/msg/Imu";
      attribute :>> softwareContractField = "angular_velocity and header";
      attribute :>> dataTypeAndUnit = "angular velocity vector in rad/s with frame metadata";
      attribute :>> timingQualityAndState = "Only with use_imu_path. Validity and timing are open.";
      attribute :>> transformationRule = "Use inertial motion with ego velocity to estimate the path.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Confirm axes, frame and prediction horizon.";
      attribute :>> evidenceOrGap = "Source contract: methodologies/sysmod-sysmlv2/pilots/aebs-physical-software-realization.yaml. No field-level runtime acceptance.";
    }
  }

  allocation predictedTrajectoryInNativeMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::egoPathPrediction to physicalSoftware.aebNode.predictedTrajectoryIn {
    item <'MAP-AEBS-NATIVE-TRAJECTORY'> predictedTrajectoryInRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Planned trajectory, not measured vehicle motion. No single VSS quantity denotes this sequence.";
      attribute :>> softwareContractArtifact = "~/input/predicted_trajectory";
      attribute :>> softwareContractMessage = "autoware_planning_msgs/msg/Trajectory";
      attribute :>> softwareContractField = "points";
      attribute :>> dataTypeAndUnit = "sequence of trajectory points with poses";
      attribute :>> timingQualityAndState = "Keep use_predicted_trajectory false at this pin.";
      attribute :>> transformationRule = "Do not consume the branch. DEF-AEBS-PHY-001 blocks path creation.";
      attribute :>> disposition = SignalMappingDisposition::deferred;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Review a corrected upstream revision and test the path before enabling it.";
      attribute :>> evidenceOrGap = "Source contract: methodologies/sysmod-sysmlv2/pilots/aebs-physical-software-realization.yaml. No field-level runtime acceptance.";
    }
  }

  allocation predictedObjectsInNativeMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::targetProcessing to physicalSoftware.aebNode.predictedObjectsIn {
    item <'MAP-AEBS-NATIVE-OBJECTS'> predictedObjectsInRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Object hypotheses with predicted motion, not one VSS obstacle distance.";
      attribute :>> softwareContractArtifact = "~/input/objects";
      attribute :>> softwareContractMessage = "autoware_perception_msgs/msg/PredictedObjects";
      attribute :>> softwareContractField = "objects";
      attribute :>> dataTypeAndUnit = "sequence of predicted objects";
      attribute :>> timingQualityAndState = "Only with use_predicted_object_data. Prediction validity is open.";
      attribute :>> transformationRule = "Select relevant objects against the ego path.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Check selection, frame and prediction age.";
      attribute :>> evidenceOrGap = "Source contract: methodologies/sysmod-sysmlv2/pilots/aebs-physical-software-realization.yaml. No field-level runtime acceptance.";
    }
  }

  allocation autowareStateInNativeMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::interventionDecision to physicalSoftware.aebNode.autowareStateIn {
    item <'MAP-AEBS-NATIVE-STATE'> autowareStateInRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Autoware lifecycle gate, not a VSS vehicle availability state.";
      attribute :>> softwareContractArtifact = "/autoware/state";
      attribute :>> softwareContractMessage = "autoware_system_msgs/msg/AutowareState";
      attribute :>> softwareContractField = "state";
      attribute :>> dataTypeAndUnit = "Autoware state enumeration";
      attribute :>> timingQualityAndState = "Conditional on check_autoware_state. No driver override input.";
      attribute :>> transformationRule = "Gate native collision processing by operating state, not by a complete arbitration policy.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Verify the configured state gate and resolve missing inhibitors.";
      attribute :>> evidenceOrGap = "Source contract: methodologies/sysmod-sysmlv2/pilots/aebs-physical-software-realization.yaml. No field-level runtime acceptance.";
    }
  }

  allocation diagnosticsOutNativeMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::healthSupervision to physicalSoftware.aebNode.diagnosticsOut {
    item <'MAP-AEBS-NATIVE-DIAGNOSTIC'> diagnosticsOutRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Node report, not a VSS health verdict or an emergency command.";
      attribute :>> softwareContractArtifact = "/diagnostics";
      attribute :>> softwareContractMessage = "diagnostic_msgs/msg/DiagnosticArray";
      attribute :>> softwareContractField = "status[].name, level and message";
      attribute :>> dataTypeAndUnit = "diagnostic task, level and string";
      attribute :>> timingQualityAndState = "The diagnostic updater reports aeb_emergency_stop. No comprehensive health policy.";
      attribute :>> transformationRule = "Preserve the collision diagnostic. Never infer general availability, display or actuation from it.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Trace diagnostic coverage and assign a separate health supervisor.";
      attribute :>> evidenceOrGap = "Source contract: methodologies/sysmod-sysmlv2/pilots/aebs-physical-software-realization.yaml. No field-level runtime acceptance.";
    }
  }

  allocation metricsOutNativeMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::collisionRiskEvaluation to physicalSoftware.aebNode.metricsOut {
    item <'MAP-AEBS-NATIVE-METRICS'> metricsOutRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Collision assessment metrics without a one-to-one VSS signal.";
      attribute :>> softwareContractArtifact = "~/metrics";
      attribute :>> softwareContractMessage = "tier4_metric_msgs/msg/MetricArray";
      attribute :>> softwareContractField = "metric array";
      attribute :>> dataTypeAndUnit = "metric entries with metric-specific units";
      attribute :>> timingQualityAndState = "Transient native observations. No publication deadline assigned.";
      attribute :>> transformationRule = "Keep the native assessment metrics separate from the intervention decision.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Confirm metric definitions and observation windows.";
      attribute :>> evidenceOrGap = "Source contract: methodologies/sysmod-sysmlv2/pilots/aebs-physical-software-realization.yaml. No field-level runtime acceptance.";
    }
  }

  allocation debugPointCloudOutNativeMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::evidenceRecording to physicalSoftware.aebNode.debugPointCloudOut {
    item <'MAP-AEBS-NATIVE-DEBUG-CLOUD'> debugPointCloudOutRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Debug points, not a VSS object track.";
      attribute :>> softwareContractArtifact = "~/debug/obstacle_pointcloud";
      attribute :>> softwareContractMessage = "sensor_msgs/msg/PointCloud2";
      attribute :>> softwareContractField = "fields, data and header";
      attribute :>> dataTypeAndUnit = "PointCloud2 binary layout and frame metadata";
      attribute :>> timingQualityAndState = "Debug stream only. No retention guarantee.";
      attribute :>> transformationRule = "Expose obstacle points for investigation without accepting them as targets.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Verify provenance and alignment with input frames.";
      attribute :>> evidenceOrGap = "Source contract: methodologies/sysmod-sysmlv2/pilots/aebs-physical-software-realization.yaml. No field-level runtime acceptance.";
    }
  }

  allocation debugMarkersOutNativeMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::evidenceRecording to physicalSoftware.aebNode.debugMarkersOut {
    item <'MAP-AEBS-NATIVE-MARKERS'> debugMarkersOutRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Visualization markers, not VSS vehicle state.";
      attribute :>> softwareContractArtifact = "~/debug/markers";
      attribute :>> softwareContractMessage = "visualization_msgs/msg/MarkerArray";
      attribute :>> softwareContractField = "markers";
      attribute :>> dataTypeAndUnit = "sequence of markers in the indicated frame";
      attribute :>> timingQualityAndState = "Debug stream only. No retention guarantee.";
      attribute :>> transformationRule = "Preserve diagnostic geometry separately from risk values.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Check marker frames and time alignment.";
      attribute :>> evidenceOrGap = "Source contract: methodologies/sysmod-sysmlv2/pilots/aebs-physical-software-realization.yaml. No field-level runtime acceptance.";
    }
  }

  allocation rssDistanceOutNativeMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::collisionRiskEvaluation to physicalSoftware.aebNode.rssDistanceOut {
    item <'MAP-AEBS-NATIVE-RSS'> rssDistanceOutRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Calculated RSS threshold, not the measured VSS range to a detected object.";
      attribute :>> softwareContractArtifact = "~/debug/rss_distance";
      attribute :>> softwareContractMessage = "tier4_debug_msgs/msg/Float32Stamped";
      attribute :>> softwareContractField = "data";
      attribute :>> dataTypeAndUnit = "float32, m";
      attribute :>> timingQualityAndState = "Debug telemetry. No guaranteed freshness or collision verdict.";
      attribute :>> transformationRule = "Expose the threshold independently of object geometry.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Compare threshold values and timestamps with the coordinator input.";
      attribute :>> evidenceOrGap = "Source contract: methodologies/sysmod-sysmlv2/pilots/aebs-physical-software-realization.yaml. No field-level runtime acceptance.";
    }
  }

  allocation processingTimeOutNativeMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::evidenceRecording to physicalSoftware.aebNode.processingTimeOut {
    item <'MAP-AEBS-NATIVE-PROCESSING'> processingTimeOutRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Execution timing of a software node, not a vehicle signal.";
      attribute :>> softwareContractArtifact = "~/debug/processing_time_detail_ms";
      attribute :>> softwareContractMessage = "autoware_utils/ProcessingTimeDetail";
      attribute :>> softwareContractField = "processing time detail";
      attribute :>> dataTypeAndUnit = "processing durations in ms";
      attribute :>> timingQualityAndState = "Debug observation, not an end-to-end deadline.";
      attribute :>> transformationRule = "Preserve the timing breakdown separately from the scenario clock.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Check time bases and retention before using these observations.";
      attribute :>> evidenceOrGap = "Source contract: methodologies/sysmod-sysmlv2/pilots/aebs-physical-software-realization.yaml. No field-level runtime acceptance.";
    }
  }

  allocation virtualWallOutNativeMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::evidenceRecording to physicalSoftware.aebNode.virtualWallOut {
    item <'MAP-AEBS-NATIVE-WALL'> virtualWallOutRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Display geometry, not a VSS warning request.";
      attribute :>> softwareContractArtifact = "~/virtual_wall";
      attribute :>> softwareContractMessage = "visualization_msgs/msg/MarkerArray";
      attribute :>> softwareContractField = "markers";
      attribute :>> dataTypeAndUnit = "sequence of visualization markers";
      attribute :>> timingQualityAndState = "Debug stream only. No HMI presentation guarantee.";
      attribute :>> transformationRule = "Keep the virtual wall separate from the driver warning path.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Confirm that no evidence rule treats a marker as driver notification.";
      attribute :>> evidenceOrGap = "Source contract: methodologies/sysmod-sysmlv2/pilots/aebs-physical-software-realization.yaml. No field-level runtime acceptance.";
    }
  }

  /*
   * Coverage records are first-class typed model elements. They distinguish an
   * absent realization, a blocked source branch, and an observable source
   * contribution from a true logical-to-physical allocation.
   */
  item def MissingPhysicalRealizationRecord :> MissingRealizationRecord;
  item def BlockedPhysicalRealizationBranchRecord :> BlockedRealizationBranchRecord;
  item def PhysicalSourceContributionRecord :> SourceContributionRecord;

  item driverWarningRealizationGap : MissingPhysicalRealizationRecord {
    doc /* The native Autoware boundary has no selected owner for DriverWarningManagement.
     * The nominal coordinator requests a warning in the bench only. It does not provide a vehicle HMI. */
    ref part systemRole = DE4SDV_AEBSLogicalArchitecture::system::warningManagement;
    ref part requiredPhysicalRole = requiredWarningProvider;
  }

  item predictedTrajectoryBranchBlocked : BlockedPhysicalRealizationBranchRecord {
    doc /*
     * The predicted-trajectory input/path branch is blocked by DEF-AEBS-PHY-001.
     * The IMU branch remains the source-available contribution to the partial
     * EgoPathPrediction allocation. To resolve this, choose one of two options.
     * Move to a reviewed upstream revision where the empty-path access is fixed.
     * Alternatively, propose an upstream patch that initializes the path before
     * path.back() and adds a regression test. Until that fix is reviewed, the
     * simulation configuration keeps use_predicted_trajectory false; disabling
     * the branch is containment, not resolution.
     */
    ref part systemRole = DE4SDV_AEBSLogicalArchitecture::system::egoPathPrediction;
    ref part physicalCandidate = physicalSoftware.aebNode;
    ref part pinnedSource = physicalSoftware.sourceArtifact;
  }

  item emergencyDiagnosticContribution : PhysicalSourceContributionRecord {
    doc /*
     * The AEB node contributes an ERROR diagnostic only. It does not realize
     * the conceptual EmergencyInterventionCoordination contract or emit the
     * conceptual EmergencyInterventionRequest.
     */
    ref part conceptualConcern = DE4SDV_AEBSLogicalArchitecture::system::emergencyCoordination;
    ref part physicalSource = physicalSoftware.aebNode;
    ref part requiredPhysicalRole = requiredDiagnosticBridge;
  }

  item healthCoverageGap : MissingPhysicalRealizationRecord {
    doc /* Complete valid/degraded/unavailable state ownership remains missing. */
    ref part systemRole = DE4SDV_AEBSLogicalArchitecture::system::healthSupervision;
    ref part requiredPhysicalRole = requiredHealthSupervisor;
  }

  item evidenceCoverageGap : MissingPhysicalRealizationRecord {
    doc /* Evidence persistence, provenance, retention, and acceptance remain missing. */
    ref part systemRole = DE4SDV_AEBSLogicalArchitecture::system::evidenceRecording;
    ref part requiredPhysicalRole = requiredEvidenceService;
  }

  dependency aebNodeTracesToPinnedSource from physicalSoftware::aebNode to physicalSoftware::sourceArtifact;

  /*
   * Required emergency chain. These dependencies expose missing downstream
   * owners without inventing message schemas, deployments, or actuation claims.
   */
  dependency aebDiagnosticNeedsFailureBridge from physicalSoftware::aebNode to requiredDiagnosticBridge;
  dependency failureBridgeNeedsEmergencyHandler from requiredDiagnosticBridge to requiredEmergencyHandler;
  dependency emergencyHandlerNeedsCommandGate from requiredEmergencyHandler to requiredCommandGate;
  dependency commandGateNeedsVehicleInterface from requiredCommandGate to requiredVehicleInterface;
  /*
   * This final dependency records the still-missing handoff from the generic
   * vehicle-platform adapter to the brake ECU and actuator. It is an integration
   * obligation for a later member-product realization, not a modeled command
   * flow and not evidence that physical braking exists in this increment.
   */
  dependency vehicleInterfaceNeedsBrakeActuation from requiredVehicleInterface to requiredBrakeActuation;

  dependency nodeNeedsRuntime from physicalSoftware::aebNode to requiredRuntime;

  /* ──────────────────────────────────────────
   * SAF physical-domain concerns and views
   * ────────────────────────────────────────── */

  concern physicalStructureConcern : PhysicalStructureConcern {
    doc /*
     * Reviewers need the selected Autoware software elements and every required
     * external physical boundary to be visible without implying deployment.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern physicalInterfaceConcern : PhysicalInterfaceConcern {
    doc /* Which ROS 2 message, protocol and port definitions govern the native AEB node?
     * Review these types separately from the bindings on the software boundary. */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern nativeExchangeConcern : PhysicalInternalExchangeConcern {
    doc /* Which public inputs and outputs delegate to the native AEB node?
     * Each binding identifies one shared endpoint, not another ROS 2 transport.
     * Review each typed port against the pinned source contract before integration. */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern physicalLogicalMappingConcern : PhysicalLogicalMappingConcern {
    doc /*
     * Reviewers need available and partial mappings separated from blocked and
     * missing responsibilities; no mapping may imply requirement satisfaction.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view aebsPhysicalSoftwareStructureView {
    viewpoint selectedPhysicalStructureViewpoint : PhysicalStructureDefinitionViewpoint {
      frame physicalStructureConcern;
    }

    expose physicalSoftware;
    expose physicalSoftware::sourceArtifact;
    expose physicalSoftware::aebNode;
    expose requiredRuntime;
    expose requiredWarningProvider;
    expose requiredDiagnosticBridge;
    expose requiredEmergencyHandler;
    expose requiredCommandGate;
    expose requiredVehicleInterface;
    expose requiredBrakeActuation;
    expose requiredHealthSupervisor;
    expose requiredEvidenceService;
    render asTreeDiagram;
  }

  view aebsPhysicalSoftwareInterfaceView {
    viewpoint selected : PhysicalInterfaceDefinitionViewpoint {
      frame physicalInterfaceConcern;
    }
    expose ROS2TopicMessage;
    expose ControlCommandMessage;
    expose PointCloud2Message;
    expose VelocityReportMessage;
    expose ImuMessage;
    expose TrajectoryMessage;
    expose PredictedObjectsMessage;
    expose AutowareStateMessage;
    expose DiagnosticArrayMessage;
    expose MetricArrayMessage;
    expose DebugPointCloudMessage;
    expose MarkerArrayMessage;
    expose Float32StampedMessage;
    expose ProcessingTimeDetailMessage;
    expose ROS2TopicEndpoint;
    expose ROS2TopicSubscription;
    expose ROS2TopicPublication;
    expose ROS2PublishSubscribeTopicInterface;
    expose PointCloud2Subscription;
    expose VelocityReportSubscription;
    expose ImuSubscription;
    expose TrajectorySubscription;
    expose PredictedObjectsSubscription;
    expose AutowareStateSubscription;
    expose DiagnosticPublication;
    expose MetricPublication;
    expose DebugPointCloudPublication;
    expose MarkerPublication;
    expose DebugDistancePublication;
    expose ProcessingTimePublication;
    expose physicalSoftware::aebNode::*;
    expose requiredRuntime;
    render asTreeDiagram;
  }

  view aebsPhysicalSoftwareDelegationView {
    viewpoint selectedNativeExchangeViewpoint : PhysicalInternalExchangeViewpoint {
      frame nativeExchangeConcern;
    }
    expose physicalSoftware;
    expose physicalSoftware::**;
    attribute depth = -1;
    attribute showAnnotationRows = false;
    attribute maxCompartmentEntries = 0;
    render asInterconnectionDiagram;
  }

  view aebsPhysicalLogicalMappingView : MVD::MatrixView {
    viewpoint selectedPhysicalLogicalMappingViewpoint : PhysicalLogicalMappingViewpoint {
      frame physicalLogicalMappingConcern;
    }
    view :>> rowView {
      expose system::stateAcquisition;
      expose system::egoPathPrediction;
      expose system::targetProcessing;
      expose system::collisionRiskEvaluation;
      expose system::interventionDecision;
      expose system::warningManagement;
      expose system::emergencyCoordination;
      expose system::healthSupervision;
      expose system::evidenceRecording;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose physicalSoftware::aebNode;
      expose requiredWarningProvider;
      expose requiredDiagnosticBridge;
      expose requiredEmergencyHandler;
      expose requiredCommandGate;
      expose requiredVehicleInterface;
      expose requiredBrakeActuation;
      expose requiredHealthSupervisor;
      expose requiredEvidenceService;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_AEBSPhysicalSoftwareRealization::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }
}
