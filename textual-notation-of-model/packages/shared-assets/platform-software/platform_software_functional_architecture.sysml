// Living Level 2 vehicle platform-software functional architecture (ADR 0029, ADR 0030).
// Refactor-equivalence provenance: consolidated from INC-MW-006 (BL-MW-010-P12)
// and INC-MW-011 (BL-MW-011-P12) anchored at baseline/pre-mbple-consolidation-2026-12.
// Phase 6 conceptual functions stay free of VSS typing and implementation stacks.

package DE4SDV_PlatformSoftwareFunctionalArchitecture {
  private import DE4SDV_VehicleBaseServicesSystem::VehicleBaseServicesSystem;
  private import DE4SDV_PlatformSoftwareOperationalContext::AEBSSignalFrame;
  private import DE4SDV_PlatformSoftwareOperationalContext::HealthStatus;
  private import DE4SDV_PlatformSoftwareOperationalContext::ReferenceVehicleSpeedSignal;
  private import DE4SDV_PlatformSoftwareOperationalContext::UpdateNotification;
  private import DE4SDV_PlatformSoftwareNeedsRequirements::*;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  // Conceptual functional exchange items (ISQ / platform-agnostic, no VSS).

  item def VehicleSignalAccessRequest {
    doc /* Request for a vehicle signal needed by an ADAS use case. */
  }

  item def VehicleSignalAccessResponse {
    doc /* Vehicle signal value with freshness and validity status. */
  }

  item def DiagnosticAccessRequest {
    doc /* Request for middleware or vehicle diagnostic status. */
  }

  item def DiagnosticAccessResponse {
    doc /* Diagnostic status returned across the platform boundary. */
  }

  item def LifecycleCoordinationRequest {
    doc /* Lifecycle request exchanged between ADAS software and platform. */
  }

  item def LifecycleCoordinationStatus {
    doc /* Observable lifecycle state at the platform boundary. */
  }

  item def HealthForwardingStatus {
    doc /* Observable health and staleness status forwarded to consumers. */
  }

  item def UpdateCoordinationStatus {
    doc /* Update status showing whether required interfaces stay valid. */
  }

  item def ServiceBindingRequest {
    doc /* Request to discover, authenticate, and bind a platform service. */
  }

  item def ServiceBindingStatus {
    doc /* Result of service discovery, authentication, and binding. */
  }

  item def SafetyPathProtectionStatus {
    doc /* Status confirming non-safety middleware failure stays contained. */
  }

  // Functional action definitions.

  action def TranslateVehicleSignal {
    doc /*
     * Translates vehicle signals, including finite reference speed conversion,
     * non-finite withholding, at-most-once delivery, and AEB velocity exclusion.
     */
    in signalRequest : VehicleSignalAccessRequest;
    in speedSample : ReferenceVehicleSpeedSignal;
    out signalResponse : VehicleSignalAccessResponse;
  }

  action def ProxyDiagnosticAccess {
    doc /* Proxies diagnostic queries and status across the platform boundary. */
    in diagnosticRequest : DiagnosticAccessRequest;
    out diagnosticResponse : DiagnosticAccessResponse;
  }

  action def CoordinateLifecycle {
    doc /*
     * Coordinates startup, readiness, degradation, shutdown, and fail-fast
     * exception termination across the integration boundary.
     */
    in lifecycleRequest : LifecycleCoordinationRequest;
    out lifecycleStatus : LifecycleCoordinationStatus;

    exhibit state lifecycleStates {
      state uninitialized;
      state initializing;
      state operational;
      state degraded;
      state shuttingDown;
      transition first uninitialized then initializing;
      transition initializing then operational;
      transition operational then degraded;
      transition degraded then operational;
      transition operational then shuttingDown;
      transition degraded then shuttingDown;
    }
  }

  action def ForwardServiceHealth {
    doc /*
     * Monitors service freshness and publishes observable stale, unavailable,
     * and restored health indications on provider loss and recovery.
     */
    in healthStatus : HealthStatus;
    out forwardedHealth : HealthForwardingStatus;

    exhibit state healthStates {
      state unavailable;
      state degraded;
      state available;
      transition first unavailable then degraded;
      transition degraded then available;
      transition available then degraded;
      transition degraded then unavailable;
    }
  }

  action def CoordinateIntegrationUpdate {
    doc /* Coordinates updates so required integration interfaces stay intact. */
    in updateNotification : UpdateNotification;
    out updateStatus : UpdateCoordinationStatus;
  }

  action def DiscoverAndBindService {
    doc /* Discovers, authenticates, and binds required services before use. */
    in bindingRequest : ServiceBindingRequest;
    out bindingStatus : ServiceBindingStatus;

    exhibit state connectionStates {
      state undiscovered;
      state discovered;
      state authenticating;
      state bound;
      state failed;
      transition first undiscovered then discovered;
      transition discovered then authenticating;
      transition authenticating then bound;
      transition discovered then failed;
      transition authenticating then failed;
      transition bound then failed;
      transition failed then discovered;
    }
  }

  action def ProtectEmergencyInterventionPath {
    doc /*
     * Keeps emergency braking commands off non-safety middleware and prevents
     * middleware failures from triggering uncontrolled intervention.
     */
    in middlewareHealth : HealthForwardingStatus;
    in lifecycleStatus : LifecycleCoordinationStatus;
    out safetyPathStatus : SafetyPathProtectionStatus;
  }

  action def CarryAEBSSignalFramesToHMI {
    doc /*
     * Carries AEBS signal frames one way in source order with provenance
     * preserved and discards frames while the HMI is unsubscribed.
     */
    in aebsSignalFrame : AEBSSignalFrame;
    out deliveredFrame : AEBSSignalFrame;
  }

  // Composite functional flow and boundary specializing VehicleBaseServicesSystem.

  action def PlatformSoftwareFunctionalFlow {
    doc /* End-to-end functional flow of vehicle platform base services. */
    in item signalRequest : VehicleSignalAccessRequest;
    in item speedSample : ReferenceVehicleSpeedSignal;
    in item diagnosticRequest : DiagnosticAccessRequest;
    in item lifecycleRequest : LifecycleCoordinationRequest;
    in item healthStatus : HealthStatus;
    in item updateNotification : UpdateNotification;
    in item bindingRequest : ServiceBindingRequest;
    in item aebsSignalFrame : AEBSSignalFrame;
    out item signalResponse : VehicleSignalAccessResponse;
    out item diagnosticResponse : DiagnosticAccessResponse;
    out item lifecycleStatus : LifecycleCoordinationStatus;
    out item forwardedHealth : HealthForwardingStatus;
    out item updateStatus : UpdateCoordinationStatus;
    out item bindingStatus : ServiceBindingStatus;
    out item safetyPathStatus : SafetyPathProtectionStatus;
    out item deliveredFrame : AEBSSignalFrame;

    action translateSignal : TranslateVehicleSignal {
      in signalRequest = PlatformSoftwareFunctionalFlow::signalRequest;
      in speedSample = PlatformSoftwareFunctionalFlow::speedSample;
      out signalResponse = PlatformSoftwareFunctionalFlow::signalResponse;
    }
    action proxyDiagnostics : ProxyDiagnosticAccess {
      in diagnosticRequest = PlatformSoftwareFunctionalFlow::diagnosticRequest;
      out diagnosticResponse = PlatformSoftwareFunctionalFlow::diagnosticResponse;
    }
    action coordinateLifecycle : CoordinateLifecycle {
      in lifecycleRequest = PlatformSoftwareFunctionalFlow::lifecycleRequest;
      out lifecycleStatus = PlatformSoftwareFunctionalFlow::lifecycleStatus;
    }
    action forwardHealth : ForwardServiceHealth {
      in healthStatus = PlatformSoftwareFunctionalFlow::healthStatus;
      out forwardedHealth = PlatformSoftwareFunctionalFlow::forwardedHealth;
    }
    action coordinateUpdate : CoordinateIntegrationUpdate {
      in updateNotification = PlatformSoftwareFunctionalFlow::updateNotification;
      out updateStatus = PlatformSoftwareFunctionalFlow::updateStatus;
    }
    action bindService : DiscoverAndBindService {
      in bindingRequest = PlatformSoftwareFunctionalFlow::bindingRequest;
      out bindingStatus = PlatformSoftwareFunctionalFlow::bindingStatus;
    }
    action protectSafetyPath : ProtectEmergencyInterventionPath {
      in middlewareHealth = forwardHealth.forwardedHealth;
      in lifecycleStatus = coordinateLifecycle.lifecycleStatus;
      out safetyPathStatus = PlatformSoftwareFunctionalFlow::safetyPathStatus;
    }
    action carryAEBSSignalFramesToHMI : CarryAEBSSignalFramesToHMI {
      in aebsSignalFrame = PlatformSoftwareFunctionalFlow::aebsSignalFrame;
      out deliveredFrame = PlatformSoftwareFunctionalFlow::deliveredFrame;
    }

    first coordinateLifecycle then protectSafetyPath;
    first forwardHealth then protectSafetyPath;
  }

  action platformSoftwareFunctionalFlow : PlatformSoftwareFunctionalFlow;

  part def PlatformSoftwareFunctionalBoundary :> VehicleBaseServicesSystem {
    doc /* Functional boundary performing all vehicle platform base services. */
    perform platformSoftwareFunctionalFlow : PlatformSoftwareFunctionalFlow;
  }

  part platformSoftwareFunctionalBoundary : PlatformSoftwareFunctionalBoundary;

  // Requirement-to-function allocations (covers all 19 living requirements).

  allocation allocReqSignalAccess
    allocate reqProvideMiddlewareSignalAccess to platformSoftwareFunctionalFlow::translateSignal;
  allocation allocReqDeliverSpeed
    allocate reqDeliverReferenceVehicleSpeed to platformSoftwareFunctionalFlow::translateSignal;
  allocation allocReqWithholdNonFiniteSpeed
    allocate reqWithholdNonFiniteSpeedSample to platformSoftwareFunctionalFlow::translateSignal;
  allocation allocReqAtMostOnceSpeed
    allocate reqDeliverSpeedSampleAtMostOnce to platformSoftwareFunctionalFlow::translateSignal;
  allocation allocReqNoSpeedToAEBVelocity
    allocate reqNoSpeedSampleToAEBVelocityInput to platformSoftwareFunctionalFlow::translateSignal;

  allocation allocReqDiagnosticAccess
    allocate reqProvideMiddlewareDiagnosticAccess to platformSoftwareFunctionalFlow::proxyDiagnostics;

  allocation allocReqCoordinateLifecycle
    allocate reqCoordinateMiddlewareLifecycle to platformSoftwareFunctionalFlow::coordinateLifecycle;
  allocation allocReqTerminateOnException
    allocate reqTerminateAdapterOnException to platformSoftwareFunctionalFlow::coordinateLifecycle;

  allocation allocReqMonitorHealth
    allocate reqMonitorMiddlewareHealth to platformSoftwareFunctionalFlow::forwardHealth;
  allocation allocReqIndicateStaleSpeed
    allocate reqIndicateStaleReferenceVehicleSpeed to platformSoftwareFunctionalFlow::forwardHealth;

  allocation allocReqCoordinateUpdates
    allocate reqCoordinateMiddlewareUpdates to platformSoftwareFunctionalFlow::coordinateUpdate;

  allocation allocReqServiceDiscovery
    allocate reqProvideServiceDiscovery to platformSoftwareFunctionalFlow::bindService;
  allocation allocReqAuthenticateBinding
    allocate reqAuthenticateServiceBinding to platformSoftwareFunctionalFlow::bindService;

  allocation allocReqIsolateSafetyPath
    allocate reqIsolateSafetyPath to platformSoftwareFunctionalFlow::protectSafetyPath;
  allocation allocReqNoEmergencyCommand
    allocate reqNoEmergencyCommandOnMiddleware to platformSoftwareFunctionalFlow::protectSafetyPath;

  allocation allocReqAEBSFrameOrder
    allocate reqDeliverAEBSSignalsInSourceOrder to platformSoftwareFunctionalFlow::carryAEBSSignalFramesToHMI;
  allocation allocReqAEBSFrameProvenance
    allocate reqPreserveAEBSSignalProvenance to platformSoftwareFunctionalFlow::carryAEBSSignalFramesToHMI;
  allocation allocReqNoGuestAppData
    allocate reqNoApplicationDataFromHMIGuest to platformSoftwareFunctionalFlow::carryAEBSSignalFramesToHMI;
  allocation allocReqDiscardUnsubscribedFrames
    allocate reqDiscardFramesWhileHMIUnsubscribed to platformSoftwareFunctionalFlow::carryAEBSSignalFramesToHMI;

  // Views and concerns.

  concern platformSoftwareFunctionsConcern : FunctionalBehaviorConcern {
    doc /*
     * Which base-service functions realize the platform-software requirements
     * before allocating them to logical components?
     */
    subject platformSoftware : VehicleBaseServicesSystem;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  view platformSoftwareFunctionBreakdownView {
    viewpoint selectedFunctionBreakdownViewpoint : SystemFunctionalBreakdownStructureViewpoint {
      frame platformSoftwareFunctionsConcern;
    }
    expose platformSoftwareFunctionalFlow;
    render asTreeDiagram;
  }

  view platformSoftwareRequirementFunctionMatrixView : MVD::MatrixView {
    viewpoint selectedRequirementFunctionViewpoint : SystemRequirementTraceabilityViewpoint {
      frame platformSoftwareFunctionsConcern;
    }
    view :>> rowView {
      expose reqProvideMiddlewareSignalAccess;
      expose reqProvideMiddlewareDiagnosticAccess;
      expose reqCoordinateMiddlewareLifecycle;
      expose reqMonitorMiddlewareHealth;
      expose reqCoordinateMiddlewareUpdates;
      expose reqIsolateSafetyPath;
      expose reqProvideServiceDiscovery;
      expose reqAuthenticateServiceBinding;
      expose reqDeliverReferenceVehicleSpeed;
      expose reqWithholdNonFiniteSpeedSample;
      expose reqIndicateStaleReferenceVehicleSpeed;
      expose reqDeliverSpeedSampleAtMostOnce;
      expose reqDeliverAEBSSignalsInSourceOrder;
      expose reqPreserveAEBSSignalProvenance;
      expose reqNoApplicationDataFromHMIGuest;
      expose reqNoEmergencyCommandOnMiddleware;
      expose reqTerminateAdapterOnException;
      expose reqDiscardFramesWhileHMIUnsubscribed;
      expose reqNoSpeedSampleToAEBVelocityInput;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose platformSoftwareFunctionalFlow::translateSignal;
      expose platformSoftwareFunctionalFlow::proxyDiagnostics;
      expose platformSoftwareFunctionalFlow::coordinateLifecycle;
      expose platformSoftwareFunctionalFlow::forwardHealth;
      expose platformSoftwareFunctionalFlow::coordinateUpdate;
      expose platformSoftwareFunctionalFlow::bindService;
      expose platformSoftwareFunctionalFlow::protectSafetyPath;
      expose platformSoftwareFunctionalFlow::carryAEBSSignalFramesToHMI;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_PlatformSoftwareFunctionalArchitecture::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }
}
