/*
 * Refactor equivalence: baseline/pre-mbple-consolidation-2026-12,
 * packages/features/driving/. Baseline record:
 * configuration-management/baselines/bl-driving-002-p11.md.
 * This move preserves the function owners and exchanges. It adds no run or verdict.
 *
 * DE4SDV driver-assistance logical architecture.
 *
 * Which technology-independent logical elements carry the four functions of
 * the candidate driver-assistance system?
 *
 * The decomposition subject is the system of interest itself, one level below
 * the functional boundary: DriverAssistanceLogicalSystem
 * specializes DriverAssistanceFunctionalBoundary, so it keeps the four
 * boundary ports and adds four logical elements. The context elements stay
 * outside and undivided. The functional architecture owns the functions.
 * DriverAssistanceResponsibility assigns each function to a logical element.
 * The standalone system and the vehicle use these assignments. They
 * do not establish realization, deployment or runtime results.
 *
 * Four elements, one per function (decision of 2026-11-15). The identity
 * recorder covers the files of the other elements before any command. It
 * sits beside the software that gives commands. The warning requester
 * isolates the hand-off that the inspected candidate lacks
 * (gapWarningOutput). The driving commander is the one command source.
 * Emergency braking stays a mode of its one function
 * (gapNoSeparateEmergencyFunction). The vehicle-ahead assessor produces the
 * assessment that both decisions take.
 *
 * REQ-DRIVING-042 orders the warning request before emergency braking.
 * REQ-DRIVING-044 orders the identity record before the first driving
 * command. Each requirement maps to functions on two elements. The warning
 * state and the candidate record carry the respective orders across those
 * elements. REQ-DRIVING-038 and REQ-DRIVING-043 constrain how the driving
 * command and the warning request travel outside the system. The software
 * realization places the elements that carry those exchanges. Nothing here
 * names a computer, a process, a transport or a signal catalogue.
 */
package DE4SDV_DriverAssistanceLogicalArchitecture {
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_TraceVocabulary::LogicalArchitecture;
  private import DE4SDV_DriverAssistanceFunctionalArchitecture::DriverAssistanceFunctionalBoundary;
  private import DE4SDV_DriverAssistanceFunctionalArchitecture::DriverAssistanceFunctionalFlow;
  private import DE4SDV_DriverAssistanceFunctionalArchitecture::driverAssistanceFunctionalFlow;
  private import DE4SDV_DriverAssistanceFunctionalArchitecture::VehicleAheadAssessment;
  private import DE4SDV_DriverAssistanceFunctionalArchitecture::WarningRequestState;
  private import DE4SDV_DriverAssistanceFunctionalArchitecture::CandidateIdentityRecord;
  private import DE4SDV_DriverAssistanceFunctionalArchitecture::FrontCameraImageInbound;
  private import DE4SDV_DriverAssistanceFunctionalArchitecture::VehicleSpeedInbound;
  private import DE4SDV_DriverAssistanceFunctionalArchitecture::DrivingCommandOutbound;
  private import DE4SDV_DriverAssistanceFunctionalArchitecture::WarningRequestOutbound;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* ──────────── The ports of the exchanges inside the driver-assistance system ──────────── */

  port def VehicleAheadAssessmentOutbound {
    doc /* The output port of the assessment of the vehicle ahead: the vehicle-ahead assessor provides it. */
    out item assessment : VehicleAheadAssessment;
  }
  port def VehicleAheadAssessmentInbound {
    doc /* The input port of the assessment of the vehicle ahead: the warning requester and the driving commander take it. */
    in item assessment : VehicleAheadAssessment;
  }
  port def WarningRequestStateOutbound {
    doc /* The output port of the warning state: the warning requester reports whether the request has started, and when. */
    out item warningState : WarningRequestState;
  }
  port def WarningRequestStateInbound {
    doc /* The input port of the warning state: the driving commander takes it before any emergency braking. */
    in item warningState : WarningRequestState;
  }
  port def CandidateIdentityRecordOutbound {
    doc /* The output port of the candidate record: the identity recorder provides it. */
    out item candidateRecord : CandidateIdentityRecord;
  }
  port def CandidateIdentityRecordInbound {
    doc /* The input port of the candidate record: the driving commander takes it before its first driving command. */
    in item candidateRecord : CandidateIdentityRecord;
  }

  /* ──────────── The four logical elements of the driver-assistance system ──────────── */

  part def CandidateIdentityRecorder {
    doc /*
     * Carries the identification of the candidate. Before the first driving
     * command of each run, it records the candidate identity, as the terms of
     * the requirements define it. It then provides that record to the driving
     * commander. The record covers the network and configuration files of the
     * other elements and comes before any of them commands. It is therefore a
     * responsibility of its own. The software realization places it beside
     * the software that gives the commands, not inside it.
     */
    port candidateRecordOut : CandidateIdentityRecordOutbound;
  }

  part def VehicleAheadAssessor {
    doc /*
     * Carries the assessment of the vehicle ahead. From each front-camera
     * image and the speed of the vehicle, it perceives the lane and the
     * closest vehicle ahead in it. It estimates the distance and the closing
     * speed. It then provides the time to collision, the needed deceleration,
     * and whether a collision is imminent. It is the one producer of the
     * assessment that both decisions take. It is also the only element that
     * reads the front-camera image, whose distance estimate depends on the
     * camera calibration (gapCameraImageAndGeometry). The perception
     * software carries this responsibility.
     */
    port frontCameraImageIn : FrontCameraImageInbound;
    port vehicleSpeedIn : VehicleSpeedInbound;
    port assessmentOut : VehicleAheadAssessmentOutbound;
  }

  part def CollisionWarningRequester {
    doc /*
     * Carries the request of the collision warning. When the assessment shows
     * an imminent collision, it starts the warning request at the boundary of
     * the system. While none is imminent, it starts no warning request. It
     * reports to the driving commander whether the request has started, and
     * when. The inspected candidate has no native warning output at this
     * boundary. A separate element isolates the added hand-off. Upstream
     * adoption stays open (gapWarningOutput). It is the only source of the
     * warning request.
     */
    port assessmentIn : VehicleAheadAssessmentInbound;
    port warningRequestOut : WarningRequestOutbound;
    port warningStateOut : WarningRequestStateOutbound;
  }

  part def DrivingCommander {
    doc /*
     * Carries the commanding of the vehicle. From the assessment and the
     * speed of the vehicle, it gives the driving command: steering and
     * acceleration. Before it has the candidate record, it gives no driving
     * command. It gives emergency braking only after the warning state shows
     * that the request has started. Emergency braking is a mode of this one
     * command function, not an element of its own. Whether the candidate's
     * braking can stand for the common capability stays open
     * (gapNoSeparateEmergencyFunction). The candidate has no independent
     * protected emergency command path. The driving commander is the one
     * command source of the system, and nothing it provides goes to
     * another element.
     */
    port assessmentIn : VehicleAheadAssessmentInbound;
    port vehicleSpeedIn : VehicleSpeedInbound;
    port warningStateIn : WarningRequestStateInbound;
    port candidateRecordIn : CandidateIdentityRecordInbound;
    port drivingCommandOut : DrivingCommandOutbound;
  }

  /* ──────────── The driver-assistance system one level inside its boundary ──────────── */

  #LogicalArchitecture part def DriverAssistanceLogicalSystem :> DriverAssistanceFunctionalBoundary {
    doc /*
     * The candidate driver-assistance system, one level inside the
     * functional boundary. It is the same system, now with its
     * four logical elements and the exchanges between them. It inherits the
     * boundary ports and delegates them to the elements that take or provide
     * their items:
     * - the front-camera image goes to the vehicle-ahead assessor;
     * - the vehicle speed goes to both the assessor and the driving commander;
     * - the driving command leaves from the driving commander;
     * - the warning request leaves from the warning requester.
     *
     * Inside the system:
     * - the assessment goes from the assessor to the warning requester and to
     *   the driving commander;
     * - the warning state goes from the warning requester to the driving
     *   commander;
     * - the candidate record goes from the identity recorder to the driving
     *   commander.
     *
     * The warning state carries the order of REQ-DRIVING-042 across two
     * elements, and the candidate record that of REQ-DRIVING-044. No exchange
     * runs from the driving commander to another element. This definition
     * names no computer, process, transport or technology.
     * The local views show driverAssistanceLogicalSystem.
     * It represents the same system as the context's candidateSystem, not a second one.
     */
    part identityRecorder : CandidateIdentityRecorder;
    part vehicleAheadAssessor : VehicleAheadAssessor;
    part warningRequester : CollisionWarningRequester;
    part drivingCommander : DrivingCommander;

    // The boundary items, delegated from the inherited ports.
    connection frontCameraImageDelegation
      connect frontCameraImageIn to vehicleAheadAssessor.frontCameraImageIn;
    connection vehicleSpeedToAssessor
      connect vehicleSpeedIn to vehicleAheadAssessor.vehicleSpeedIn;
    connection vehicleSpeedToCommander
      connect vehicleSpeedIn to drivingCommander.vehicleSpeedIn;
    connection drivingCommandDelegation
      connect drivingCommander.drivingCommandOut to drivingCommandOut;
    connection warningRequestDelegation
      connect warningRequester.warningRequestOut to warningRequestOut;

    // The exchanges between the elements, in the order of the functional flow.
    connection assessmentToRequester
      connect vehicleAheadAssessor.assessmentOut to warningRequester.assessmentIn;
    connection assessmentToCommander
      connect vehicleAheadAssessor.assessmentOut to drivingCommander.assessmentIn;
    connection warningStateExchange
      connect warningRequester.warningStateOut to drivingCommander.warningStateIn;
    connection candidateRecordExchange
      connect identityRecorder.candidateRecordOut to drivingCommander.candidateRecordIn;
  }

  part driverAssistanceLogicalSystem : DriverAssistanceLogicalSystem {
    doc /* The local views use this part to show the same system as the context's candidateSystem. */
  }

  /* ─────────────── Function-to-logical-element allocations (allocatedTo) ─────────────── */

  allocation def DriverAssistanceResponsibility {
    end assistanceBehavior : DriverAssistanceFunctionalFlow;
    end assistanceOwner : DriverAssistanceLogicalSystem;

    allocation candidateIdentityResponsibility
      allocate assistanceBehavior.identifyCandidate to assistanceOwner.identityRecorder;
    allocation vehicleAheadAssessmentResponsibility
      allocate assistanceBehavior.assessVehicleAhead to assistanceOwner.vehicleAheadAssessor;
    allocation collisionWarningResponsibility
      allocate assistanceBehavior.requestWarning to assistanceOwner.warningRequester;
    allocation drivingCommandResponsibility
      allocate assistanceBehavior.commandVehicle to assistanceOwner.drivingCommander;
  }

  allocation driverAssistanceAssignment : DriverAssistanceResponsibility
    allocate driverAssistanceFunctionalFlow to driverAssistanceLogicalSystem;

  /* ─────────────────────────────── Views ─────────────────────────────── */

  concern driverAssistanceLogicalStructureConcern : ConceptualStructureConcern {
    doc /*
     * System architects and software developers need the logical elements
     * of the driver-assistance system, one level inside its functional
     * boundary. To place software, they need each element's responsibility,
     * its ports, which elements exist, and why each stands alone.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view driverAssistanceLogicalStructureView {
    viewpoint selectedLogicalStructureViewpoint : SystemStructureDefinitionViewpoint {
      frame driverAssistanceLogicalStructureConcern;
    }
    expose driverAssistanceLogicalSystem;
    expose driverAssistanceLogicalSystem::identityRecorder;
    expose driverAssistanceLogicalSystem::vehicleAheadAssessor;
    expose driverAssistanceLogicalSystem::warningRequester;
    expose driverAssistanceLogicalSystem::drivingCommander;
    filter not (@ SysML::AllocationUsage);
    render asTreeDiagram;
  }

  concern driverAssistanceFunctionMappingConcern : ConceptualFunctionMappingConcern {
    doc /*
     * System architects and verification engineers need each function
     * allocated to the logical element that carries it. Each element must
     * carry at least one function. This mapping guides software placement
     * and identifies which functions to exercise when checking a
     * requirement.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  view driverAssistanceFunctionMappingView : MVD::MatrixView {
    viewpoint selectedFunctionMappingViewpoint : SystemFunctionMappingViewpoint {
      frame driverAssistanceFunctionMappingConcern;
    }
    view :>> rowView {
      expose driverAssistanceFunctionalFlow::identifyCandidate;
      expose driverAssistanceFunctionalFlow::assessVehicleAhead;
      expose driverAssistanceFunctionalFlow::requestWarning;
      expose driverAssistanceFunctionalFlow::commandVehicle;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose driverAssistanceLogicalSystem::identityRecorder;
      expose driverAssistanceLogicalSystem::vehicleAheadAssessor;
      expose driverAssistanceLogicalSystem::warningRequester;
      expose driverAssistanceLogicalSystem::drivingCommander;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_DriverAssistanceLogicalArchitecture::DriverAssistanceResponsibility::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  concern driverAssistanceInternalExchangeConcern : ConceptualInternalExchangeConcern {
    doc /*
     * Systems engineers and software developers need the exchanges between
     * the logical elements of the driver-assistance system, with each item
     * and its direction:
     * - the warning state, across which REQ-DRIVING-042 orders the warning
     *   request before the emergency braking;
     * - the candidate record, across which REQ-DRIVING-044 orders the
     *   identity record before the first driving command;
     * - the assessment that both decisions take;
     * - the boundary items delegated to the elements that take or provide
     *   them.
     *
     * The software realization selects a technology for each exchange.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view driverAssistanceInternalExchangeView {
    viewpoint selectedInternalExchangeViewpoint : SystemInternalExchangeViewpoint {
      frame driverAssistanceInternalExchangeConcern;
    }
    expose driverAssistanceLogicalSystem;
    expose driverAssistanceLogicalSystem::**;
    filter not (@ SysML::AllocationUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    render asInterconnectionDiagram;
  }
}
