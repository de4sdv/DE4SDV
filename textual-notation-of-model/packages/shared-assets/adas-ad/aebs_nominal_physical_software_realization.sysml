// Source: baseline/pre-mbple-consolidation-2026-12, packages/features/aebs/.
// Record: configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md.
// Extract the coordinator from aebs_evidence.sysml. Match the current ROS 2 interface,
// not a replay of the archived campaign. Keep the native Autoware gap separate.
package DE4SDV_AEBSNominalPhysicalSoftwareRealization {
  private import DE4SDV_TraceVocabulary::PhysicalSoftwareRealization;
  private import DE4SDV_MethodProcess::SystemToSoftwareSignalMappingCandidate;
  private import DE4SDV_MethodProcess::LogicalToSoftwareSignalMappingRecord;
  private import DE4SDV_MethodProcess::SignalMappingDisposition;
  private import DE4SDV_AEBSPhysicalSoftwareRealization::PartialLogicalToPhysicalSoftwareRealization;
  private import DE4SDV_AEBSPhysicalSoftwareRealization::ControlCommandMessage;
  private import DE4SDV_AEBSPhysicalSoftwareRealization::PointCloud2Message;
  private import DE4SDV_AEBSPhysicalSoftwareRealization::DiagnosticArrayMessage;
  private import DE4SDV_AEBSPhysicalSoftwareRealization::Float32StampedMessage;

  item def DriverOverrideSample {
    attribute active : DE4SDV_VSS_Extensions::Vehicle_ADAS_AEBS_DriverOverride_IsActive;
  }
  item def DriverWarningRequest {
    doc /* A request only. No driver display or warning modality is selected. */
    attribute requested : DE4SDV_VSS_Extensions::Vehicle_ADAS_AEBS_DriverWarning_IsActive;
  }
  item def EgoMotionObservation {
    doc /* Candidate vehicle speed from longitudinal odometry, not a velocity setpoint. */
    attribute speed : COVESA_VSS::SignalDefinitions::Vehicle_Speed;
  }
  item def EmergencyBrakingRequest :> ControlCommandMessage {
    doc /* Direct nominal-path demand. Neither an MRM request nor evidence of actuation. */
  }
  item def BrakingLifecycleState;
  item def OverrideEvaluation {
    attribute sourceValue : DE4SDV_VSS_Extensions::Vehicle_ADAS_AEBS_DriverOverride_IsActive;
  }
  item def OverrideAuthorization :> DiagnosticArrayMessage {
    attribute sourceValue : DE4SDV_VSS_Extensions::Vehicle_ADAS_AEBS_DriverOverride_IsActive[0..1];
  }
  item def CoordinatorRiskAssessment {
    doc /* The nearest point need not identify a detected object. Neither it nor RSS is a VSS object range. */
    attribute pointDistanceMetres : ScalarValues::Real;
    attribute warning : DE4SDV_VSS_Extensions::Vehicle_ADAS_AEBS_DriverWarning_IsActive;
    attribute intervention : DE4SDV_VSS_Extensions::Vehicle_ADAS_AEBS_EmergencyBraking_IsCommanded;
  }

  port def RiskTelemetryInput {
    in item riskTelemetry : Float32StampedMessage;
  }
  port def RiskTelemetryOutput {
    out item riskTelemetry : Float32StampedMessage;
  }
  port def ObstacleCloudInput {
    in item cloud : PointCloud2Message;
  }
  port def InterventionDiagnosticInput {
    in item interventionDiagnostic : DiagnosticArrayMessage;
  }
  port def InterventionDiagnosticOutput {
    out item interventionDiagnostic : DiagnosticArrayMessage;
  }
  port def OverrideSampleInput {
    in item overrideSample : DriverOverrideSample;
  }
  port def EgoMotionInput {
    in item egoMotion : EgoMotionObservation;
  }
  port def NominalCommandInput {
    in item command : ControlCommandMessage;
  }
  port def NominalCommandOutput {
    out item command : ControlCommandMessage;
  }
  port def WarningRequestInput {
    in item warningRequest : DriverWarningRequest;
  }
  port def WarningRequestOutput {
    out item warningRequest : DriverWarningRequest;
  }
  port def BrakingRequestInput {
    in item brakingRequest : EmergencyBrakingRequest;
  }
  port def BrakingRequestOutput {
    out item brakingRequest : EmergencyBrakingRequest;
  }
  port def LifecycleStateInput {
    in item lifecycleState : BrakingLifecycleState;
  }
  port def LifecycleStateOutput {
    out item lifecycleState : BrakingLifecycleState;
  }
  port def OverrideAuthorizationInput {
    in item authorization : OverrideAuthorization;
  }
  port def OverrideAuthorizationOutput {
    out item authorization : OverrideAuthorization;
  }
  port def OverrideEvaluationInput {
    in item evaluation : OverrideEvaluation;
  }
  port def OverrideEvaluationOutput {
    out item evaluation : OverrideEvaluation;
  }
  port def RiskAssessmentInput {
    in item assessment : CoordinatorRiskAssessment;
  }
  port def RiskAssessmentOutput {
    out item assessment : CoordinatorRiskAssessment;
  }

  part def NominalAEBSCoordinatorRole {
    doc /*
     * This software contributes to three logical responsibilities in the nominal moving-target bench.
     * It uses native RSS telemetry and obstacle geometry for a warning request, independently of override.
     * Only a fresh conscious override inhibits the transition to latched braking on the exact native diagnostic.
     * Only the nominal evidence case requires a fresh false sample. Missing or stale input is not proof of clearance.
     * The coordinator releases the latch after a verified held stop.
     * It does not implement full intervention arbitration, warning presentation or physical actuation.
     */
    port riskTelemetryIn : RiskTelemetryInput;
    port obstacleCloudIn : ObstacleCloudInput;
    port interventionDiagnosticIn : InterventionDiagnosticInput;
    port overrideSampleIn : OverrideSampleInput;
    port egoMotionIn : EgoMotionInput;
    port nominalCommandIn : NominalCommandInput;
    port controlCommandOut : NominalCommandOutput;
    port warningRequestOut : WarningRequestOutput;
    port brakingRequestOut : BrakingRequestOutput;
    port lifecycleStateOut : LifecycleStateOutput;
    port overrideAuthorizationOut : OverrideAuthorizationOutput;
    port overrideEvaluationOut : OverrideEvaluationOutput;
    port riskAssessmentOut : RiskAssessmentOutput;
  }

  // Standalone allocation target, not a selection, host assignment or deployment.
  #PhysicalSoftwareRealization part nominalCoordinator : NominalAEBSCoordinatorRole;

  allocation warningManagementNominalPartial : PartialLogicalToPhysicalSoftwareRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system::warningManagement to nominalCoordinator;
  allocation interventionDecisionNominalPartial : PartialLogicalToPhysicalSoftwareRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system::interventionDecision to nominalCoordinator;
  allocation emergencyCoordinationNominalPartial : PartialLogicalToPhysicalSoftwareRealization
    allocate DE4SDV_AEBSLogicalArchitecture::system::emergencyCoordination to nominalCoordinator;

  allocation riskTelemetryInMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::warningManagement to nominalCoordinator.riskTelemetryIn {
    item <'MAP-AEBS-NOMINAL-RSS'> riskTelemetryInRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Native RSS threshold, not measured object distance. No VSS threshold equivalent.";
      attribute :>> softwareContractArtifact = "/control/autonomous_emergency_braking/debug/rss_distance";
      attribute :>> softwareContractMessage = "tier4_debug_msgs/msg/Float32Stamped";
      attribute :>> softwareContractField = "data";
      attribute :>> dataTypeAndUnit = "float32, m";
      attribute :>> timingQualityAndState = "Use receipt age, not the debug message stamp. The default geometry bound is 0.2 s.";
      attribute :>> transformationRule = "Cache a finite nonnegative threshold. Invalidate the cache on other values.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Check the native RSS debug stream and its time base.";
      attribute :>> evidenceOrGap = "Source: implementation/aebs-autoware-nominal-vehicle-target-bench/src/de4sdv_aebs_009b_bench/de4sdv_aebs_009b_bench/aebs_coordinator.py. No vehicle integration evidence.";
    }
  }

  allocation obstacleCloudInMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::warningManagement to nominalCoordinator.obstacleCloudIn {
    item <'MAP-AEBS-NOMINAL-CLOUD'> obstacleCloudInRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Segmented cloud, not a scalar vehicle signal. The nearest point is not yet a bumper gap.";
      attribute :>> softwareContractArtifact = "/perception/obstacle_segmentation/pointcloud";
      attribute :>> softwareContractMessage = "sensor_msgs/msg/PointCloud2";
      attribute :>> softwareContractField = "fields, point_step, is_bigendian, data";
      attribute :>> dataTypeAndUnit = "float32 x coordinates, m";
      attribute :>> timingQualityAndState = "Receipt age must be within the geometry bound. Missing x or invalid stride leaves the cache unchanged.";
      attribute :>> transformationRule = "Take the minimum finite positive x. Subtract the 3.74 m front offset and floor at zero for warning evaluation.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Confirm the cloud frame, geometry and stride before reuse.";
      attribute :>> evidenceOrGap = "Source: implementation/aebs-autoware-nominal-vehicle-target-bench/src/de4sdv_aebs_009b_bench/de4sdv_aebs_009b_bench/aebs_coordinator.py. No vehicle integration evidence.";
    }
  }

  allocation interventionDiagnosticInMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::interventionDecision to nominalCoordinator.interventionDiagnosticIn {
    item <'MAP-AEBS-NOMINAL-DIAGNOSTIC'> interventionDiagnosticInRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Native diagnostic status, not a vehicle warning signal or brake command.";
      attribute :>> softwareContractArtifact = "/diagnostics";
      attribute :>> softwareContractMessage = "diagnostic_msgs/msg/DiagnosticArray";
      attribute :>> softwareContractField = "header.stamp, status[].name, level, message";
      attribute :>> dataTypeAndUnit = "ROS time, string, byte, string";
      attribute :>> timingQualityAndState = "Evaluate against the diagnostic source stamp. Check geometry before changing latch state.";
      attribute :>> transformationRule = "Require autonomous_emergency_braking: aeb_emergency_stop, ERROR and [AEB]: Emergency Brake.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Check the exact diagnostic tuple against the pinned node.";
      attribute :>> evidenceOrGap = "Source: implementation/aebs-autoware-nominal-vehicle-target-bench/src/de4sdv_aebs_009b_bench/de4sdv_aebs_009b_bench/aebs_coordinator.py. No vehicle integration evidence.";
    }
  }

  allocation overrideSampleInMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::interventionDecision to nominalCoordinator.overrideSampleIn {
    item <'MAP-AEBS-NOMINAL-OVERRIDE'> overrideSampleInRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "The typed source represents conscious override. The stamp is source time, not a vehicle signal.";
      attribute :>> softwareContractArtifact = "/de4sdv/aebs_009b/driver_override";
      attribute :>> softwareContractMessage = "autoware_internal_debug_msgs/msg/BoolStamped";
      attribute :>> softwareContractField = "data, stamp";
      attribute :>> dataTypeAndUnit = "boolean, ROS time";
      attribute :>> timingQualityAndState = "At the diagnostic stamp only a fresh true sample inhibits latching. The default source age bound is 0.2 s.";
      attribute :>> transformationRule = "Classify missing, malformed, future and stale sources separately. None proves a fresh clear sample.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Replay the override dispositions independently of warning timing.";
      attribute :>> evidenceOrGap = "Source: implementation/aebs-autoware-nominal-vehicle-target-bench/src/de4sdv_aebs_009b_bench/de4sdv_aebs_009b_bench/aebs_coordinator.py. No vehicle integration evidence.";
    }
  }

  allocation egoMotionInMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::emergencyCoordination to nominalCoordinator.egoMotionIn {
    item <'MAP-AEBS-NOMINAL-MOTION'> egoMotionInRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Longitudinal odometry supplies the speed magnitude candidate. The stamp is not a speed.";
      attribute :>> softwareContractArtifact = "/localization/kinematic_state";
      attribute :>> softwareContractMessage = "nav_msgs/msg/Odometry";
      attribute :>> softwareContractField = "twist.twist.linear.x, header.stamp";
      attribute :>> dataTypeAndUnit = "signed m/s, ROS time";
      attribute :>> timingQualityAndState = "Default stop hold 0.5 s at at most 0.1 m/s. Maximum sample age and receipt gap are 0.2 s.";
      attribute :>> transformationRule = "Use absolute longitudinal velocity in m/s for the latch. Verify the unit and frame before any Vehicle.Speed projection.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Check source age, speed conversion and continuity at release.";
      attribute :>> evidenceOrGap = "Source: implementation/aebs-autoware-nominal-vehicle-target-bench/src/de4sdv_aebs_009b_bench/de4sdv_aebs_009b_bench/aebs_coordinator.py. No vehicle integration evidence.";
    }
  }

  allocation nominalCommandInMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::emergencyCoordination to nominalCoordinator.nominalCommandIn {
    item <'MAP-AEBS-NOMINAL-NOMINAL'> nominalCommandInRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Input setpoints, not measured speed or acceleration. No VSS observation represents this control vector.";
      attribute :>> softwareContractArtifact = "/de4sdv/aebs_009b/nominal_control_cmd";
      attribute :>> softwareContractMessage = "autoware_control_msgs/msg/Control";
      attribute :>> softwareContractField = "stamp, lateral, longitudinal";
      attribute :>> dataTypeAndUnit = "ROS time, lateral and longitudinal control fields";
      attribute :>> timingQualityAndState = "No periodic output before the first nominal input. No command freshness guarantee.";
      attribute :>> transformationRule = "Retain the latest input as the basis for the command.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Check command freshness and retention after release.";
      attribute :>> evidenceOrGap = "Source: implementation/aebs-autoware-nominal-vehicle-target-bench/src/de4sdv_aebs_009b_bench/de4sdv_aebs_009b_bench/aebs_coordinator.py. No vehicle integration evidence.";
    }
  }

  allocation controlCommandOutMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::emergencyCoordination to nominalCoordinator.controlCommandOut {
    item <'MAP-AEBS-NOMINAL-CONTROL'> controlCommandOutRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Gate input setpoints, not measured motion. No VSS observation represents the command vector.";
      attribute :>> softwareContractArtifact = "/control/trajectory_follower/control_cmd";
      attribute :>> softwareContractMessage = "autoware_control_msgs/msg/Control";
      attribute :>> softwareContractField = "stamp, lateral, longitudinal.stamp, velocity, acceleration, jerk";
      attribute :>> dataTypeAndUnit = "ROS time, lateral control, m/s, m/s^2, m/s^3";
      attribute :>> timingQualityAndState = "Publish on the 0.05 s timer after nominal input, including outside braking.";
      attribute :>> transformationRule = "Restamp the command and its longitudinal component. Apply braking setpoints during the latch.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Confirm the sole publisher and the gate input remap independently of braking evidence.";
      attribute :>> evidenceOrGap = "Source: implementation/aebs-autoware-nominal-vehicle-target-bench/src/de4sdv_aebs_009b_bench/de4sdv_aebs_009b_bench/aebs_coordinator.py. No vehicle integration evidence.";
    }
  }

  allocation warningRequestOutMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::warningManagement to nominalCoordinator.warningRequestOut {
    item <'MAP-AEBS-NOMINAL-WARNING'> warningRequestOutRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Typed warning request, not driver presentation or a native diagnostic.";
      attribute :>> softwareContractArtifact = "/de4sdv/aebs_009b/warning_request";
      attribute :>> softwareContractMessage = "std_msgs/msg/Bool";
      attribute :>> softwareContractField = "data";
      attribute :>> dataTypeAndUnit = "boolean";
      attribute :>> timingQualityAndState = "Evaluate with fresh geometry on periodic ticks and before latching on an intervention diagnostic.";
      attribute :>> transformationRule = "Latch while armed if bumper gap is at most RSS plus the margin (default 3.0 m). Clear on verified release.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Check the 0.8 s lead from observed publications. Resolve presentation and escalation separately.";
      attribute :>> evidenceOrGap = "Source: implementation/aebs-autoware-nominal-vehicle-target-bench/src/de4sdv_aebs_009b_bench/de4sdv_aebs_009b_bench/aebs_coordinator.py. No vehicle integration evidence.";
    }
  }

  allocation brakingRequestOutMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::emergencyCoordination to nominalCoordinator.brakingRequestOut {
    item <'MAP-AEBS-NOMINAL-BRAKING'> brakingRequestOutRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Direct demand on the nominal path. No VSS observation represents this vector of setpoints.";
      attribute :>> softwareContractArtifact = "/de4sdv/aebs_009b/emergency_braking_request";
      attribute :>> softwareContractMessage = "autoware_control_msgs/msg/Control";
      attribute :>> softwareContractField = "stamp, longitudinal.velocity, longitudinal.acceleration, longitudinal.jerk";
      attribute :>> dataTypeAndUnit = "ROS time, m/s, m/s^2, m/s^3";
      attribute :>> timingQualityAndState = "Publish only while braking is latched and a nominal input exists.";
      attribute :>> transformationRule = "Publish the braking command with zero velocity, configured acceleration (default -6.0) and jerk -10.0.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Compare to the simultaneous gate input. Do not equate the request with vehicle response.";
      attribute :>> evidenceOrGap = "Source: implementation/aebs-autoware-nominal-vehicle-target-bench/src/de4sdv_aebs_009b_bench/de4sdv_aebs_009b_bench/aebs_coordinator.py. No vehicle integration evidence.";
    }
  }

  allocation lifecycleStateOutMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::emergencyCoordination to nominalCoordinator.lifecycleStateOut {
    item <'MAP-AEBS-NOMINAL-LIFECYCLE'> lifecycleStateOutRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Internal latch state, not a VSS vehicle or brake actuator state.";
      attribute :>> softwareContractArtifact = "/de4sdv/aebs_009b/coordination_state";
      attribute :>> softwareContractMessage = "std_msgs/msg/String";
      attribute :>> softwareContractField = "data";
      attribute :>> dataTypeAndUnit = "string, no unit";
      attribute :>> timingQualityAndState = "Publish on each timer tick after nominal input. Release is absorbing for this scenario.";
      attribute :>> transformationRule = "Use armed, braking_latched or released_verified_stop. Diagnostic clearing does not release the latch.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Cross-check transitions against diagnostic and odometry observations.";
      attribute :>> evidenceOrGap = "Source: implementation/aebs-autoware-nominal-vehicle-target-bench/src/de4sdv_aebs_009b_bench/de4sdv_aebs_009b_bench/aebs_coordinator.py. No vehicle integration evidence.";
    }
  }

  allocation overrideAuthorizationOutMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::interventionDecision to nominalCoordinator.overrideAuthorizationOut {
    item <'MAP-AEBS-NOMINAL-AUTHORIZATION'> overrideAuthorizationOutRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Typed override value if present. Diagnostic disposition and stamps are not VSS signals.";
      attribute :>> softwareContractArtifact = "/de4sdv/aebs_009d/override_authorization";
      attribute :>> softwareContractMessage = "diagnostic_msgs/msg/DiagnosticArray";
      attribute :>> softwareContractField = "header.stamp, status[].message, status[].values";
      attribute :>> dataTypeAndUnit = "ROS time, disposition and string key-value pairs";
      attribute :>> timingQualityAndState = "Publish on the intervention diagnostic, not on each override input.";
      attribute :>> transformationRule = "Preserve both stamps and the source value. The string none indicates absence, not false.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Replay the diagnostic decision against the source time.";
      attribute :>> evidenceOrGap = "Source: implementation/aebs-autoware-nominal-vehicle-target-bench/src/de4sdv_aebs_009b_bench/de4sdv_aebs_009b_bench/aebs_coordinator.py. No vehicle integration evidence.";
    }
  }

  allocation overrideEvaluationOutMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::interventionDecision to nominalCoordinator.overrideEvaluationOut {
    item <'MAP-AEBS-NOMINAL-EVALUATION'> overrideEvaluationOutRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Typed override source value with derived clearance and timing metadata, not raw input.";
      attribute :>> softwareContractArtifact = "/de4sdv/aebs_009b/override_evaluated_clear";
      attribute :>> softwareContractMessage = "std_msgs/msg/String";
      attribute :>> softwareContractField = "data: clear, source_value, source_age_s, source_stamp, context, diagnostic_source_stamp";
      attribute :>> dataTypeAndUnit = "JSON, booleans, seconds and strings";
      attribute :>> timingQualityAndState = "Report only when a source exists. The clear flag requires fresh receipt and source times.";
      attribute :>> transformationRule = "Report false source and both ages in range as clear. Keep intervention and monitoring contexts distinct.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Check the evaluated flag separately from the authorization diagnostic.";
      attribute :>> evidenceOrGap = "Source: implementation/aebs-autoware-nominal-vehicle-target-bench/src/de4sdv_aebs_009b_bench/de4sdv_aebs_009b_bench/aebs_coordinator.py. No vehicle integration evidence.";
    }
  }

  allocation riskAssessmentOutMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_AEBSLogicalArchitecture::system::warningManagement to nominalCoordinator.riskAssessmentOut {
    item <'MAP-AEBS-NOMINAL-RISK'> riskAssessmentOutRecord : LogicalToSoftwareSignalMappingRecord {
      attribute :>> semanticSource = "Request states and two non-VSS quantities: point distance before object association and an RSS threshold.";
      attribute :>> softwareContractArtifact = "/de4sdv/aebs_009b/risk_assessment";
      attribute :>> softwareContractMessage = "std_msgs/msg/String";
      attribute :>> softwareContractField = "data: rss_distance_m, object_distance_m, warning, intervention";
      attribute :>> dataTypeAndUnit = "JSON, m, m, boolean, boolean";
      attribute :>> timingQualityAndState = "Publish on a periodic tick with nominal input and fresh geometry.";
      attribute :>> transformationRule = "Report point distance before bumper correction. The intervention field records latch activity, not measured deceleration.";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "Check point distance and warning provenance independently of native RSS.";
      attribute :>> evidenceOrGap = "Source: implementation/aebs-autoware-nominal-vehicle-target-bench/src/de4sdv_aebs_009b_bench/de4sdv_aebs_009b_bench/aebs_coordinator.py. No vehicle integration evidence.";
    }
  }
}
