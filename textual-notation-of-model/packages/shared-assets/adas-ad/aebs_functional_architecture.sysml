// Source: baseline/pre-mbple-consolidation-2026-12, packages/features/aebs/.
// Record: configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md.
// Preserve the seven actions, their order, exchanges and port bindings.
// The subject vehicle owns the chain. Its performed usage is the allocation target.
package DE4SDV_AEBSFunctionalArchitecture {
  private import DE4SDV_AEBSOperationalContext::AEBSSubjectVehicle;
  private import DE4SDV_MethodViewpoints::*;
  private import SAF_Viewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import Views::*;

  item def VehicleMotionState {
    doc /*
     * Abstract state needed to reason about subject-vehicle motion for the AEBS vehicle-target slice.
     * GAP-AEBS-FUNC-001: Review the units, sampling assumptions and operating
     * limits before fixing the interface.
     */
    attribute vehicleSpeed : ISQ::SpeedValue;
    attribute longitudinalAcceleration : ISQ::AccelerationValue;
  }

  item def ForwardTargetState {
    doc /*
     * Abstract state of the vehicle target ahead of the subject vehicle.
     * GAP-AEBS-FUNC-002: Confirm the target type, observation source and
     * assumptions about relative distance and relative speed.
     */
    attribute obstacleDistance : ISQ::LengthValue;
    attribute obstacleTimeGap : ISQ::DurationValue;
  }

  item def CollisionRiskAssessment {
    doc /*
     * Functional assessment that forward collision risk is imminent under selected operating conditions.
     * GAP-AEBS-FUNC-003 and GAP-AEBS-INT-003: The threshold, time-to-collision
     * criterion and activation logic remain open. A typed port does not settle
     * them.
     * The warning flag and risk assessment inform warning, override, braking
     * and event recording. The warning type informs warning and recording,
     * not the override or braking decision.
     */
    attribute obstacleWarning : ScalarValues::Boolean;
    attribute obstacleWarningType : ScalarValues::String;
    attribute collisionRiskDetected : ScalarValues::Boolean;
  }

  item def DriverWarningRequest {
    doc /*
     * Functional request to warn the driver when selected warning conditions are met.
     * GAP-AEBS-FUNC-004 and GAP-AEBS-INT-004: Review modality, timing and
     * observability with the HMI provider. Only the warning command targets the
     * HMI. The flag and type are observations for the recorder, not proof of
     * presentation. The catalogue lists undefined, cross traffic and blind spot,
     * but no forward-collision value. An emergency-stop diagnostic does not
     * establish a driver warning.
     */
    attribute obstacleWarning : ScalarValues::Boolean;
    attribute obstacleWarningType : ScalarValues::String;
    attribute driverWarningActive : ScalarValues::Boolean;
  }

  item def DriverOverrideInput {
    doc /*
     * Functional input indicating conscious driver override of AEBS intervention.
     * GAP-AEBS-FUNC-006 and GAP-AEBS-INT-006: No direct generated VSS path was
     * identified. The proposed extension does not equate observed input with the
     * override decision. Review conscious versus unconscious input, threshold,
     * duration and suitability for upstream VSS.
     */
    attribute driverOverrideActive : ScalarValues::Boolean;
  }

  item def DriverOverrideDecision {
    doc /*
     * Decide whether conscious driver override prevents or modifies intervention.
     * The derived decision semantics remain open. Review them with the threshold,
     * duration and extension questions on DriverOverrideInput.
     */
    attribute driverOverrideActive : ScalarValues::Boolean;
  }

  item def EmergencyBrakingCommand {
    doc /*
     * Functional command expectation for emergency braking when activation conditions are met and no override prevents intervention.
     * GAP-AEBS-FUNC-005 and GAP-AEBS-INT-005: Review authority, priority and
     * arbitration for the proposed command extension before proposing it upstream.
     * The command targets the braking subsystem. ebaEngaged reports status to
     * braking and recording. brakeLightActive reports status to lighting and
     * recording. Neither observation is the command. This chain does not actuate
     * the brakes.
     */
    attribute ebaEngaged : ScalarValues::Boolean;
    attribute brakeLightActive : ScalarValues::Boolean;
    attribute emergencyBrakingCommanded : ScalarValues::Boolean;
  }

  item def AEBSFailureStatus {
    doc /*
     * Functional status indicating detected AEBS-related failure conditions.
     * GAP-AEBS-FUNC-007 and GAP-AEBS-INT-007: Decide which EBA, ABS and
     * AEBS-specific errors affect safe operation. The failure model and aggregation
     * rules for the two subsystem signals and the proposed extension remain open.
     */
    attribute ebaError : ScalarValues::Boolean;
    attribute absError : ScalarValues::Boolean;
    attribute aebsError : ScalarValues::Boolean;
  }

  item def FailureIndicationRequest {
    doc /*
     * Functional request to indicate AEBS-related failure without hiding safe-operation concerns.
     * GAP-AEBS-FUNC-008 and GAP-AEBS-INT-008: Review the proposed extension with
     * HMI and diagnostics providers. The indication policy and suitability for a
     * standard VSS signal remain open.
     */
    attribute failureIndicationActive : ScalarValues::Boolean;
  }

  item def AEBSEvidenceEvent {
    doc /*
     * Functional event record seed for later verification, validation, and evidence-baseline work.
     * GAP-AEBS-FUNC-009 and GAP-AEBS-INT-009: An event is not persistent evidence.
     * Review schema, log destination, timing, retention and the proposed
     * extension's suitability for upstream VSS.
     */
    attribute evidenceEventRecorded : ScalarValues::Boolean;
  }

  action def AcquireVehicleAndTargetState {
    doc /*
     * GAP-AEBS-INT-010: Acquisition is internal. Whether motion and target
     * observations should enter through functional ports depends on sensor
     * ownership. External observations in the logical model do not settle that
     * decision.
     */
    out vehicleMotionState : VehicleMotionState;
    out forwardTargetState : ForwardTargetState;
  }

  action def AssessForwardCollisionRisk {
    in vehicleMotionState : VehicleMotionState;
    in forwardTargetState : ForwardTargetState;
    out collisionRiskAssessment : CollisionRiskAssessment;
  }

  action def RequestDriverWarning {
    in collisionRiskAssessment : CollisionRiskAssessment;
    out driverWarningRequest : DriverWarningRequest;
  }

  action def EvaluateDriverOverride {
    in driverOverrideInput : DriverOverrideInput;
    in collisionRiskAssessment : CollisionRiskAssessment;
    out driverOverrideDecision : DriverOverrideDecision;
  }

  action def RequestEmergencyBraking {
    in collisionRiskAssessment : CollisionRiskAssessment;
    in driverOverrideDecision : DriverOverrideDecision;
    out emergencyBrakingCommand : EmergencyBrakingCommand;
  }

  action def MonitorAEBSFailureStatus {
    in aebsFailureStatus : AEBSFailureStatus;
    out failureIndicationRequest : FailureIndicationRequest;
  }

  action def RecordAEBSEvidenceEvent {
    in collisionRiskAssessment : CollisionRiskAssessment;
    in driverWarningRequest : DriverWarningRequest;
    in emergencyBrakingCommand : EmergencyBrakingCommand;
    in failureIndicationRequest : FailureIndicationRequest;
    out aebsEvidenceEvent : AEBSEvidenceEvent;
  }

  action def VehicleTargetAEBSFunctionalFlow {
    in item driverOverrideInput : DriverOverrideInput;
    in item aebsFailureStatus : AEBSFailureStatus;
    out item driverWarningRequest : DriverWarningRequest;
    out item emergencyBrakingCommand : EmergencyBrakingCommand;
    out item failureIndicationRequest : FailureIndicationRequest;
    out item aebsEvidenceEvent : AEBSEvidenceEvent;

    action acquireState : AcquireVehicleAndTargetState {
      out vehicleMotionState;
      out forwardTargetState;
    }

    action assessRisk : AssessForwardCollisionRisk {
      in vehicleMotionState;
      in forwardTargetState;
      out collisionRiskAssessment;
    }

    flow from acquireState.vehicleMotionState to assessRisk.vehicleMotionState;
    flow from acquireState.forwardTargetState to assessRisk.forwardTargetState;
    first acquireState then assessRisk;

    action requestWarning : RequestDriverWarning {
      in collisionRiskAssessment;
      out driverWarningRequest = VehicleTargetAEBSFunctionalFlow::driverWarningRequest;
    }

    flow from assessRisk.collisionRiskAssessment to requestWarning.collisionRiskAssessment;
    first assessRisk then requestWarning;

    action evaluateOverride : EvaluateDriverOverride {
      in driverOverrideInput = VehicleTargetAEBSFunctionalFlow::driverOverrideInput;
      in collisionRiskAssessment;
      out driverOverrideDecision;
    }

    flow from assessRisk.collisionRiskAssessment to evaluateOverride.collisionRiskAssessment;
    first assessRisk then evaluateOverride;

    action requestBraking : RequestEmergencyBraking {
      in collisionRiskAssessment;
      in driverOverrideDecision;
      out emergencyBrakingCommand = VehicleTargetAEBSFunctionalFlow::emergencyBrakingCommand;
    }

    flow from assessRisk.collisionRiskAssessment to requestBraking.collisionRiskAssessment;
    flow from evaluateOverride.driverOverrideDecision to requestBraking.driverOverrideDecision;
    first evaluateOverride then requestBraking;

    action monitorFailure : MonitorAEBSFailureStatus {
      in aebsFailureStatus = VehicleTargetAEBSFunctionalFlow::aebsFailureStatus;
      out failureIndicationRequest = VehicleTargetAEBSFunctionalFlow::failureIndicationRequest;
    }

    action recordEvidence : RecordAEBSEvidenceEvent {
      in collisionRiskAssessment;
      in driverWarningRequest;
      in emergencyBrakingCommand;
      in failureIndicationRequest;
      out aebsEvidenceEvent = VehicleTargetAEBSFunctionalFlow::aebsEvidenceEvent;
    }

    flow from assessRisk.collisionRiskAssessment to recordEvidence.collisionRiskAssessment;
    flow from requestWarning.driverWarningRequest to recordEvidence.driverWarningRequest;
    flow from requestBraking.emergencyBrakingCommand to recordEvidence.emergencyBrakingCommand;
    flow from monitorFailure.failureIndicationRequest to recordEvidence.failureIndicationRequest;
    first requestBraking then recordEvidence;
    first monitorFailure then recordEvidence;
  }

  action vehicleTargetAEBSFunctionalFlow : VehicleTargetAEBSFunctionalFlow;

  // Inbound interface port definitions

  port def DriverOverrideInputInbound {
    doc /* Inbound port for conscious driver override of AEBS intervention. */
    in item driverOverrideInput : DriverOverrideInput;
  }

  port def AEBSFailureStatusInbound {
    doc /* Inbound port for detected AEBS-related failure conditions. */
    in item aebsFailureStatus : AEBSFailureStatus;
  }

  // Outbound interface port definitions

  port def DriverWarningRequestOutbound {
    doc /* Outbound port for driver warning requests when warning conditions are met. */
    out item driverWarningRequest : DriverWarningRequest;
  }

  port def EmergencyBrakingCommandOutbound {
    doc /* Outbound port for emergency braking commands when activation conditions are met. */
    out item emergencyBrakingCommand : EmergencyBrakingCommand;
  }

  port def FailureIndicationRequestOutbound {
    doc /* Outbound port for AEBS failure indication requests. */
    out item failureIndicationRequest : FailureIndicationRequest;
  }

  port def AEBSEvidenceEventOutbound {
    doc /* Outbound port for AEBS evidence event records for later V&V work. */
    out item aebsEvidenceEvent : AEBSEvidenceEvent;
  }

  // Functional chain with typed boundary ports

  part def VehicleTargetAEBSFunctionalChain {
    doc /* This chain owns the ports and performs the vehicle-target flow.
     * It assigns no sensing hardware, software or host. */

    port driverOverrideInputIn : DriverOverrideInputInbound;
    port aebsFailureStatusIn : AEBSFailureStatusInbound;
    port driverWarningRequestOut : DriverWarningRequestOutbound;
    port emergencyBrakingCommandOut : EmergencyBrakingCommandOutbound;
    port failureIndicationRequestOut : FailureIndicationRequestOutbound;
    port aebsEvidenceEventOut : AEBSEvidenceEventOutbound;

    perform vehicleTargetAEBSFunctionalFlow : VehicleTargetAEBSFunctionalFlow {
      in item driverOverrideInput = driverOverrideInputIn.driverOverrideInput;
      in item aebsFailureStatus = aebsFailureStatusIn.aebsFailureStatus;
      out item driverWarningRequest = driverWarningRequestOut.driverWarningRequest;
      out item emergencyBrakingCommand = emergencyBrakingCommandOut.emergencyBrakingCommand;
      out item failureIndicationRequest = failureIndicationRequestOut.failureIndicationRequest;
      out item aebsEvidenceEvent = aebsEvidenceEventOut.aebsEvidenceEvent;
    }
  }

  part def AEBSSubjectVehicleFunctionalBoundary :> AEBSSubjectVehicle {
    part vehicleTargetAEBSFunctionalChain : VehicleTargetAEBSFunctionalChain;
  }

  concern functionalBehaviorConcern : FunctionalBehaviorConcern {
    doc /*
     * Reviewers need the AEBS functional responsibilities, information
     * items, flows, and sequencing visible with requirement trace.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern functionalInterfaceConcern : FunctionalInterfaceConcern {
    doc /*
     * Reviewers need the AEBS functional boundary ports, signal
     * character, direction, and the functional chain that owns them.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view aebsFunctionalArchitectureView {
    viewpoint selectedFunctionalBehaviorViewpoint : SystemFunctionalBreakdownStructureViewpoint {
      frame functionalBehaviorConcern;
    }

    expose VehicleTargetAEBSFunctionalFlow;
    render asTreeDiagram;
  }

  view aebsFunctionalInterfaceView {
    viewpoint selectedFunctionalInterfaceViewpoint : SystemInterfaceDefinitionViewpoint {
      frame functionalInterfaceConcern;
    }

    expose AEBSSubjectVehicleFunctionalBoundary;
    expose VehicleTargetAEBSFunctionalChain;
    expose DE4SDV_AEBSFunctionalArchitecture::*[
      istype SysML::PortDefinition or istype SysML::ItemDefinition
    ];
    render asTreeDiagram;
  }
}