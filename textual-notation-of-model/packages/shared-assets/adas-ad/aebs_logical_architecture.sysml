// Source: baseline/pre-mbple-consolidation-2026-12, packages/features/aebs/.
// Record: configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md.
// Preserve the logical decomposition, exchanges and allocation endpoints of the vehicle-target chain.
package DE4SDV_AEBSLogicalArchitecture {
  private import DE4SDV_AEBSFunctionalArchitecture::*;
  private import SAF_Viewpoints::*;
  private import DE4SDV_TraceVocabulary::LogicalArchitecture;
  private import DE4SDV_Stakeholders::*;
  private import SysideViews::**;
  private import Views::*;

  /* ──────────────────────────────────────────
   * Conceptual information definitions
   * ────────────────────────────────────────── */

  enum def AEBSAvailabilityKind {
    unavailable;
    degraded;
    valid;
  }

  enum def AEBSInterventionKind {
    none;
    interventionRequested;
    inhibited;
  }

  item def AEBSOperatingContext {
    doc /*
     * Technology-neutral intervention-eligibility and inhibition context
     * supplied to the conceptual decision boundary. Concrete providers and
     * middleware are deferred to physical realization. System lifecycle and
     * AEBS availability are intentionally excluded; they have separate owners.
     *
     * This logical contract remains opaque. The
     * eligibility and inhibition facts carried by the item are not yet defined
     * as attributes because their source requirements and value domains remain
     * open. The item name establishes an exchange boundary, not a complete
     * data schema.
     */
  }

  item def PredictedEgoPath {
    doc /*
     * Technology-neutral predicted subject-vehicle path used for target
     * relevance and collision-risk evaluation. No trajectory message,
     * geometry representation, or prediction mechanism is selected here.
     *
     * This logical contract remains opaque.
     * Horizon, coordinate frame, validity, timing, uncertainty, and path
     * representation remain requirements/interface gaps. The item name
     * establishes the conceptual producer-consumer boundary without inventing
     * a physical or software schema.
     */
  }

  item def InterventionDecision {
    doc /*
     * Conceptual emergency-intervention intent after considering collision risk,
     * intervention eligibility/inhibition context, driver override, degradation,
     * and other inhibiting conditions.
     */
    attribute intervention : AEBSInterventionKind;
  }

  item def EmergencyInterventionRequest {
    doc /*
     * Technology-neutral request for emergency intervention after arbitration.
     * It expresses AEBS intent only. Brake-command values, lighting status,
     * vehicle-control arbitration, and actuator engagement are physical-domain
     * responsibilities, not functions of this logical element.
     * DEC-AEBS-LOG-003: Trace to EmergencyBrakingCommand without specializing it. A
     * request conveys intent, not a brake command. Only an affirmative arbitrated
     * decision initiates a request. Retention is separate from that decision.
     */
    attribute intervention : AEBSInterventionKind;
  }

  dependency emergencyRequestFunctionalTrace
    from EmergencyInterventionRequest to EmergencyBrakingCommand;

  item def AEBSDegradationState {
    doc /*
     * Conceptual valid/degraded/unavailable result from health supervision.
     * Concrete diagnostic codes and middleware health services are deferred.
     */
    attribute availability : AEBSAvailabilityKind;
  }

  item def ObservationHealthStatus {
    doc /*
     * Conceptual freshness, consistency, and validity status produced while
     * acquiring vehicle-motion and target observations.
     *
     * This logical contract remains opaque.
     * The observation-specific status dimensions, timing, and aggregation
     * semantics remain requirements/interface gaps. AEBS availability is not
     * carried by this item; it is carried by AEBSDegradationState and solely
     * owned and produced by HealthAndDegradationSupervision.
     */
  }

  /* ──────────────────────────────────────────
   * Conceptual port definitions
   * ────────────────────────────────────────── */

  port def VehicleMotionInput {
    in item vehicleMotionState : VehicleMotionState;
  }

  port def VehicleMotionOutput {
    out item vehicleMotionState : VehicleMotionState;
  }

  port def ForwardTargetInput {
    in item forwardTargetState : ForwardTargetState;
  }

  port def ForwardTargetOutput {
    out item forwardTargetState : ForwardTargetState;
  }

  port def PredictedEgoPathInput {
    in item predictedEgoPath : PredictedEgoPath;
  }

  port def PredictedEgoPathOutput {
    out item predictedEgoPath : PredictedEgoPath;
  }

  port def CollisionRiskInput {
    in item collisionRiskAssessment : CollisionRiskAssessment;
  }

  port def CollisionRiskOutput {
    out item collisionRiskAssessment : CollisionRiskAssessment;
  }

  port def DriverOverrideInputPort {
    in item driverOverrideInput : DriverOverrideInput;
  }

  port def OperatingContextInput {
    in item operatingContext : AEBSOperatingContext;
  }

  port def InterventionDecisionInput {
    in item interventionDecision : InterventionDecision;
  }

  port def InterventionDecisionOutput {
    out item interventionDecision : InterventionDecision;
  }

  port def AEBSFailureStatusInput {
    in item aebsFailureStatus : AEBSFailureStatus;
  }

  port def DegradationStateInput {
    in item degradationState : AEBSDegradationState;
  }

  port def DegradationStateOutput {
    out item degradationState : AEBSDegradationState;
  }

  port def ObservationHealthInput {
    in item observationHealthStatus : ObservationHealthStatus;
  }

  port def ObservationHealthOutput {
    out item observationHealthStatus : ObservationHealthStatus;
  }

  port def DriverWarningRequestInput {
    in item driverWarningRequest : DriverWarningRequest;
  }

  port def DriverWarningRequestOutput {
    out item driverWarningRequest : DriverWarningRequest;
  }

  port def EmergencyInterventionInput {
    in item emergencyInterventionRequest : EmergencyInterventionRequest;
  }

  port def EmergencyInterventionOutput {
    out item emergencyInterventionRequest : EmergencyInterventionRequest;
  }

  port def FailureIndicationInput {
    in item failureIndicationRequest : FailureIndicationRequest;
  }

  port def FailureIndicationOutput {
    out item failureIndicationRequest : FailureIndicationRequest;
  }

  port def AEBSEvidenceEventOutput {
    out item aebsEvidenceEvent : AEBSEvidenceEvent;
  }

  /* ──────────────────────────────────────────
   * Conceptual component definitions
   * ────────────────────────────────────────── */

  part def StateAcquisitionAndNormalization {
    doc /*
     * Validates and normalizes vehicle-motion and target observations without
     * selecting a concrete sensor, service provider, or middleware.
     * GAP-AEBS-LOG-013: The opaque ObservationHealthStatus needs observation
     * freshness, consistency, validity, timing and aggregation rules. It does not
     * carry AEBS availability.
     */
    port vehicleMotionIn : VehicleMotionInput;
    port targetObservationIn : ForwardTargetInput;
    port normalizedVehicleStateOut : VehicleMotionOutput;
    port normalizedTargetStateOut : ForwardTargetOutput;
    port observationHealthOut : ObservationHealthOutput;
  }

  part def EgoPathPrediction {
    doc /*
     * Produces a technology-neutral predicted ego path from normalized vehicle motion.
     * GAP-AEBS-LOG-009: The opaque PredictedEgoPath needs a horizon, frame,
     * validity, timing, uncertainty and representation.
     * GAP-AEBS-LOG-010: Speed and longitudinal acceleration alone do not justify
     * prediction. Resolve pose, frame, timestamp and validity for VehicleMotionState.
     * Provide heading or curvature, or justify a straight-line assumption.
     */
    port vehicleMotionIn : VehicleMotionInput;
    port predictedEgoPathOut : PredictedEgoPathOutput;
  }

  part def TargetProcessing {
    doc /*
     * Selects and characterizes targets relevant to the predicted ego path.
     * GAP-AEBS-LOG-011: Distance and time gap alone do not justify path-relative
     * selection. Resolve identity, extent, frame, timestamp and validity for
     * ForwardTargetState. Establish lateral relevance or justify an in-path
     * assumption.
     */
    port targetStateIn : ForwardTargetInput;
    port predictedEgoPathIn : PredictedEgoPathInput;
    port relevantTargetStateOut : ForwardTargetOutput;
  }

  part def CollisionRiskEvaluation {
    doc /*
     * Assesses forward collision risk from vehicle state, relevant target
     * state, predicted path, and explicitly open braking assumptions.
     * GAP-AEBS-LOG-001: Quantify thresholds, braking assumptions, activation timing
     * and operating ranges.
     */
    port vehicleMotionIn : VehicleMotionInput;
    port relevantTargetStateIn : ForwardTargetInput;
    port predictedEgoPathIn : PredictedEgoPathInput;
    port collisionRiskOut : CollisionRiskOutput;
  }

  part def InterventionDecisionAndArbitration {
    doc /*
     * Decides emergency-intervention intent while considering intervention
     * eligibility/inhibition context, driver override, degradation, and other
     * inhibiting conditions.
     * GAP-AEBS-LOG-003: Define override qualification, duration, priority and
     * release.
     * GAP-AEBS-LOG-008: The opaque AEBSOperatingContext needs eligibility and
     * inhibition facts and value domains. It carries neither lifecycle nor
     * availability.
     */
    port collisionRiskIn : CollisionRiskInput;
    port driverOverrideIn : DriverOverrideInputPort;
    port operatingContextIn : OperatingContextInput;
    port degradationStateIn : DegradationStateInput;
    port interventionDecisionOut : InterventionDecisionOutput;

    exhibit state overrideStates {
      state noOverride;
      state overrideAccepted;
    }
  }

  part def DriverWarningManagement {
    doc /*
     * Produces a conceptual driver-warning request without prescribing HMI technology.
     * GAP-AEBS-LOG-002: Define modality, timing, escalation and observability
     * independently of intervention and override.
     */
    port collisionRiskIn : CollisionRiskInput;
    port driverWarningRequestOut : DriverWarningRequestOutput;

    exhibit state warningStates {
      doc /* Warning state remains independent from override and intervention state. */
      state inactive;
      state warningRequested;
    }
  }

  part def EmergencyInterventionCoordination {
    doc /*
     * Issues and retains a conceptual emergency-intervention request only from an
     * affirmative arbitrated decision. Physical emergency supervision, command
     * gating, vehicle interfacing, and brake actuation lie outside this logical role.
     * GAP-AEBS-LOG-004: Define retention criteria and release authority.
     */
    port interventionDecisionIn : InterventionDecisionInput;
    port emergencyInterventionOut : EmergencyInterventionOutput;

    exhibit state interventionStates {
      doc /*
       * Emergency-state ownership is explicit. Numeric retention and release
       * guards remain open requirements and are not invented here.
       */
      state inactive;
      state interventionRequested;
      state emergencyActive;
    }
  }

  part def HealthAndDegradationSupervision {
    doc /*
     * Sole conceptual owner of valid, degraded, and unavailable AEBS operation;
     * reconciles input and subsystem health and requests failure indication.
     * GAP-AEBS-LOG-005: Define the policy for missing, stale, inconsistent and
     * failed inputs.
     */
    port failureStatusIn : AEBSFailureStatusInput;
    port observationHealthIn : ObservationHealthInput;
    port degradationStateOut : DegradationStateOutput;
    port failureIndicationOut : FailureIndicationOutput;

    exhibit state availabilityStates {
      state valid;
      state degraded;
      state unavailable;
    }
  }

  part def EvidenceRecording {
    doc /*
     * Observes risk, decision, degradation, warning, intervention, and failure
     * events and emits a conceptual evidence event. Storage technology, retention,
     * and evidence acceptance criteria remain open.
     * GAP-AEBS-LOG-006: Define event schema, timing, storage, retention and
     * acceptance criteria.
     */
    port collisionRiskIn : CollisionRiskInput;
    port interventionDecisionIn : InterventionDecisionInput;
    port degradationStateIn : DegradationStateInput;
    port driverWarningRequestIn : DriverWarningRequestInput;
    port emergencyInterventionIn : EmergencyInterventionInput;
    port failureIndicationIn : FailureIndicationInput;
    port evidenceEventOut : AEBSEvidenceEventOutput;
  }

  /* ──────────────────────────────────────────
   * Conceptual system composition and exchanges
   * ────────────────────────────────────────── */

  #LogicalArchitecture part def VehicleTargetAEBSLogicalSystem {
    doc /*
     * Technology-neutral conceptual realization of the vehicle-target AEBS
     * functional baseline. Conceptual elements own responsibilities and exchange
     * typed information; no physical software or hardware realization is
     * implied.
     * DEC-AEBS-LOG-001: Use a decomposed, rule-based first realization. Separate
     * path prediction and target relevance from risk evaluation to expose
     * interfaces, failures and evidence when assessing the fit to Autoware.
     * DEC-AEBS-LOG-002: An integrated policy is an alternative decomposition.
     * Learned and hybrid mechanisms are alternatives to rules. Do not model a
     * variation without a concrete second realization. Keep driver override, health
     * supervision, emergency-state retention, degradation and evidence recording
     * independent of the risk mechanism.
     * DEC-AEBS-LOG-004: Keep middleware and adapters in physical realization. The
     * ROS 2/DDS runtime and candidate services such as S-CORE and Android SDV/AAOS
     * are not interchangeable. Vehicle control, emergency intervention and driver
     * override are safety-control services. Vehicle state, target observation,
     * lifecycle and operating mode, health and diagnostics, warning and HMI, and
     * evidence and persistency are platform services.
     * A physical realization shall not insert an unverified HLOS or generic
     * vehicle-platform middleware into the emergency-control path.
     * GAP-AEBS-LOG-007 (deferred to INC-AEBS-007/008): Select providers and
     * adapters for vehicle state, target observations, lifecycle, HMI, diagnostics
     * and persistency in physical realization. Source inspection does not close
     * these contracts.
     * GAP-AEBS-LOG-012: Define lifecycle triggers, guards and the source contract.
     * AEBSOperatingContext does not carry lifecycle. The state dimensions are
     * independent, not mutually exclusive.
     */

    port vehicleMotionObservationIn : VehicleMotionInput;
    port targetObservationIn : ForwardTargetInput;
    port driverOverrideObservationIn : DriverOverrideInputPort;
    port operatingContextIn : OperatingContextInput;
    port subsystemHealthIn : AEBSFailureStatusInput;

    port driverWarningRequestOut : DriverWarningRequestOutput;
    port emergencyInterventionRequestOut : EmergencyInterventionOutput;
    port failureIndicationRequestOut : FailureIndicationOutput;
    port evidenceEventOut : AEBSEvidenceEventOutput;

    part stateAcquisition : StateAcquisitionAndNormalization;
    part egoPathPrediction : EgoPathPrediction;
    part targetProcessing : TargetProcessing;
    part collisionRiskEvaluation : CollisionRiskEvaluation;
    part interventionDecision : InterventionDecisionAndArbitration;
    part warningManagement : DriverWarningManagement;
    part emergencyCoordination : EmergencyInterventionCoordination;
    part healthSupervision : HealthAndDegradationSupervision;
    part evidenceRecording : EvidenceRecording;

    exhibit state lifecycleStates {
      doc /*
       * System lifecycle is independent from component-owned warning,
       * intervention, and availability state machines.
       */
      state standby;
      state monitoring;
    }

    // Boundary delegation binds external ports to their conceptual owners.
    bind vehicleMotionObservationIn = stateAcquisition.vehicleMotionIn;
    bind targetObservationIn = stateAcquisition.targetObservationIn;
    bind driverOverrideObservationIn = interventionDecision.driverOverrideIn;
    bind operatingContextIn = interventionDecision.operatingContextIn;
    bind subsystemHealthIn = healthSupervision.failureStatusIn;

    // State, path, target, and risk exchanges.
    flow from stateAcquisition.normalizedVehicleStateOut.vehicleMotionState
      to egoPathPrediction.vehicleMotionIn.vehicleMotionState;
    flow from stateAcquisition.normalizedVehicleStateOut.vehicleMotionState
      to collisionRiskEvaluation.vehicleMotionIn.vehicleMotionState;
    flow from stateAcquisition.normalizedTargetStateOut.forwardTargetState
      to targetProcessing.targetStateIn.forwardTargetState;
    flow from stateAcquisition.observationHealthOut.observationHealthStatus
      to healthSupervision.observationHealthIn.observationHealthStatus;
    flow from egoPathPrediction.predictedEgoPathOut.predictedEgoPath
      to targetProcessing.predictedEgoPathIn.predictedEgoPath;
    flow from egoPathPrediction.predictedEgoPathOut.predictedEgoPath
      to collisionRiskEvaluation.predictedEgoPathIn.predictedEgoPath;
    flow from targetProcessing.relevantTargetStateOut.forwardTargetState
      to collisionRiskEvaluation.relevantTargetStateIn.forwardTargetState;

    // Risk, decision, warning, intervention, health, and evidence exchanges.
    flow from collisionRiskEvaluation.collisionRiskOut.collisionRiskAssessment
      to interventionDecision.collisionRiskIn.collisionRiskAssessment;
    flow from collisionRiskEvaluation.collisionRiskOut.collisionRiskAssessment
      to warningManagement.collisionRiskIn.collisionRiskAssessment;
    flow from collisionRiskEvaluation.collisionRiskOut.collisionRiskAssessment
      to evidenceRecording.collisionRiskIn.collisionRiskAssessment;

    flow from healthSupervision.degradationStateOut.degradationState
      to interventionDecision.degradationStateIn.degradationState;
    flow from healthSupervision.degradationStateOut.degradationState
      to evidenceRecording.degradationStateIn.degradationState;

    flow from interventionDecision.interventionDecisionOut.interventionDecision
      to emergencyCoordination.interventionDecisionIn.interventionDecision;
    flow from interventionDecision.interventionDecisionOut.interventionDecision
      to evidenceRecording.interventionDecisionIn.interventionDecision;

    bind driverWarningRequestOut = warningManagement.driverWarningRequestOut;
    flow from warningManagement.driverWarningRequestOut.driverWarningRequest
      to evidenceRecording.driverWarningRequestIn.driverWarningRequest;

    bind emergencyInterventionRequestOut = emergencyCoordination.emergencyInterventionOut;
    flow from emergencyCoordination.emergencyInterventionOut.emergencyInterventionRequest
      to evidenceRecording.emergencyInterventionIn.emergencyInterventionRequest;

    bind failureIndicationRequestOut = healthSupervision.failureIndicationOut;
    flow from healthSupervision.failureIndicationOut.failureIndicationRequest
      to evidenceRecording.failureIndicationIn.failureIndicationRequest;

    bind evidenceEventOut = evidenceRecording.evidenceEventOut;
  }

  part system : VehicleTargetAEBSLogicalSystem;

  /*
   * Functional-to-conceptual responsibility allocation. One functional action may
   * allocate to multiple conceptual elements when the conceptual decomposition makes
   * previously combined responsibilities explicit.
   */
  allocation def FunctionalToSystemResponsibility;

  allocation def AEBSResponsibility {
    doc /* The same assignments apply to the standalone AEBS and the AEBS in the vehicle.
         * Intervention decision decides the request. Emergency coordination coordinates it. */
    end response : VehicleTargetAEBSFunctionalFlow;
    end aebs : VehicleTargetAEBSLogicalSystem;

    allocation acquireStateAllocation : FunctionalToSystemResponsibility
      allocate response.acquireState to aebs.stateAcquisition;

    allocation assessRiskPathAllocation : FunctionalToSystemResponsibility
      allocate response.assessRisk to aebs.egoPathPrediction;
    allocation assessRiskTargetAllocation : FunctionalToSystemResponsibility
      allocate response.assessRisk to aebs.targetProcessing;
    allocation assessRiskEvaluationAllocation : FunctionalToSystemResponsibility
      allocate response.assessRisk to aebs.collisionRiskEvaluation;

    allocation requestWarningAllocation : FunctionalToSystemResponsibility
      allocate response.requestWarning to aebs.warningManagement;
    allocation evaluateOverrideAllocation : FunctionalToSystemResponsibility
      allocate response.evaluateOverride to aebs.interventionDecision;

    allocation requestBrakingDecisionAllocation : FunctionalToSystemResponsibility
      allocate response.requestBraking to aebs.interventionDecision;
    allocation requestBrakingCoordinationAllocation : FunctionalToSystemResponsibility
      allocate response.requestBraking to aebs.emergencyCoordination;

    allocation monitorFailureAllocation : FunctionalToSystemResponsibility
      allocate response.monitorFailure to aebs.healthSupervision;
    allocation recordEvidenceAllocation : FunctionalToSystemResponsibility
      allocate response.recordEvidence to aebs.evidenceRecording;
  }

  allocation aebsAssignment : AEBSResponsibility
    allocate vehicleTargetAEBSFunctionalFlow to system;

  /* ──────────────────────────────────────────
   * Concerns and human-reviewable views
   * ────────────────────────────────────────── */

  concern conceptualStructureConcern : ConceptualStructureConcern {
    doc /*
     * Reviewers need the conceptual AEBS boundary, decomposition, responsibility
     * ownership, and conceptual/physical separation to be explicit.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern conceptualInternalExchangeConcern : ConceptualInternalExchangeConcern {
    doc /*
     * Reviewers need typed boundary and internal exchanges, direction, and
     * delegation to conceptual owners without middleware leakage.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern conceptualFunctionMappingConcern : ConceptualFunctionMappingConcern {
    doc /*
     * Reviewers need every AEBS functional action allocated to one or more
     * conceptual elements without implying physical realization.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view aebsSystemStructureView {
    viewpoint selectedSystemStructureViewpoint : SystemStructureDefinitionViewpoint {
      frame conceptualStructureConcern;
    }

    expose system;
    expose system::stateAcquisition;
    expose system::egoPathPrediction;
    expose system::targetProcessing;
    expose system::collisionRiskEvaluation;
    expose system::interventionDecision;
    expose system::warningManagement;
    expose system::emergencyCoordination;
    expose system::healthSupervision;
    expose system::evidenceRecording;
    /*
     * This is a decomposition view. The tree renderer may list ports owned by
     * the exposed parts, but it does not render the bind and flow edges below.
     * Port connectivity is defined in VehicleTargetAEBSLogicalSystem and
     * selected by aebsSystemInternalExchangeView.
     */
    render asTreeDiagram;
  }

  view aebsSystemInternalExchangeView {
    viewpoint selectedSystemInternalExchangeViewpoint : SystemInternalExchangeViewpoint {
      frame conceptualInternalExchangeConcern;
    }

    /*
     * The selection includes boundary ports, bindings, flows and components.
     * The diagram shows the boundary bindings as endpoint pairs. It does not
     * show the internal flows. Read their direction and endpoints in the
     * flow statements of VehicleTargetAEBSLogicalSystem.
     */
    expose system;
    expose system::**;
    attribute depth = -1;
    attribute showAnnotationRows = false;
    attribute maxCompartmentEntries = 0;
    render asInterconnectionDiagram;
  }

  view aebsSystemFunctionMappingView : MVD::MatrixView {
    viewpoint selectedSystemFunctionMappingViewpoint : SystemFunctionMappingViewpoint {
      frame conceptualFunctionMappingConcern;
    }
    view :>> rowView {
      expose vehicleTargetAEBSFunctionalFlow::acquireState;
      expose vehicleTargetAEBSFunctionalFlow::assessRisk;
      expose vehicleTargetAEBSFunctionalFlow::requestWarning;
      expose vehicleTargetAEBSFunctionalFlow::evaluateOverride;
      expose vehicleTargetAEBSFunctionalFlow::requestBraking;
      expose vehicleTargetAEBSFunctionalFlow::monitorFailure;
      expose vehicleTargetAEBSFunctionalFlow::recordEvidence;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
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
    view :>> cellView {
      expose DE4SDV_AEBSLogicalArchitecture::AEBSResponsibility::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }
}
