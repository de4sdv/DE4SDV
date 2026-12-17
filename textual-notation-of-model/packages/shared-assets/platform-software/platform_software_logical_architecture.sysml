// Living Level 2 vehicle platform-software logical architecture (SAF Conceptual Domain, ADR 0030).
// Refactor-equivalence provenance: consolidated from INC-MW-007 (BL-MW-010-P12)
// and INC-MW-011 (BL-MW-011-P12) anchored at baseline/pre-mbple-consolidation-2026-12.
// Hardware- and middleware-implementation-agnostic Vehicle Base Services.

package DE4SDV_PlatformSoftwareLogicalArchitecture {
  private import DE4SDV_VehicleBaseServicesSystem::VehicleBaseServicesSystem;
  private import DE4SDV_PlatformSoftwareFunctionalArchitecture::*;
  private import DE4SDV_PlatformSoftwareOperationalContext::AEBSSignalFrame;
  private import DE4SDV_PlatformSoftwareOperationalContext::HealthStatus;
  private import DE4SDV_PlatformSoftwareOperationalContext::UpdateNotification;
  private import DE4SDV_TraceVocabulary::LogicalArchitecture;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  // Logical service boundary ports.

  port def SignalAccessApplicationPort {
    doc /* Port exchanging vehicle-signal requests and responses. */
    in item signalRequest : VehicleSignalAccessRequest;
    out item signalResponse : VehicleSignalAccessResponse;
  }

  port def DiagnosticApplicationPort {
    doc /* Port exchanging diagnostic requests and responses. */
    in item diagnosticRequest : DiagnosticAccessRequest;
    out item diagnosticResponse : DiagnosticAccessResponse;
  }

  port def LifecycleApplicationPort {
    doc /* Port exchanging lifecycle requests and status. */
    in item lifecycleRequest : LifecycleCoordinationRequest;
    out item lifecycleStatus : LifecycleCoordinationStatus;
  }

  port def HealthApplicationPort {
    doc /* Port observing service health and forwarding degradation status. */
    in item healthStatus : HealthStatus;
    out item forwardedHealth : HealthForwardingStatus;
  }

  port def UpdateApplicationPort {
    doc /* Port coordinating software update notifications and interface status. */
    in item updateNotification : UpdateNotification;
    out item updateStatus : UpdateCoordinationStatus;
  }

  port def ServiceBindingApplicationPort {
    doc /* Port discovering, authenticating, and binding platform services. */
    in item bindingRequest : ServiceBindingRequest;
    out item bindingStatus : ServiceBindingStatus;
  }

  port def SafetyPathObservationPort {
    doc /* Port reporting emergency-path isolation status. */
    out item safetyPathStatus : SafetyPathProtectionStatus;
  }

  port def HMIFrameRelayPort {
    doc /* One-way port forwarding AEBS signal frames to the HMI consumer. */
    in item frameIn : AEBSSignalFrame;
    out item frameOut : AEBSSignalFrame;
  }

  // Hardware- and middleware-agnostic logical components.

  part def SignalTranslator {
    doc /* Translates vehicle signals across the platform boundary. */
    port application : SignalAccessApplicationPort;
  }

  part def DiagnosticProxy {
    doc /* Proxies diagnostic queries and status for boundary health checks. */
    port application : DiagnosticApplicationPort;
  }

  part def LifecycleBridge {
    doc /* Coordinates lifecycle transitions across application and platform. */
    port application : LifecycleApplicationPort;
  }

  part def HealthProxy {
    doc /* Monitors service freshness and reports degradation and safety status. */
    port application : HealthApplicationPort;
    port safetyObservation : SafetyPathObservationPort;
  }

  part def UpdateCoordinator {
    doc /* Coordinates updates so required interfaces stay valid. */
    port application : UpdateApplicationPort;
  }

  part def ServiceBindingManager {
    doc /* Discovers, authenticates, and binds required platform services. */
    port application : ServiceBindingApplicationPort;
  }

  part def HMIFrameRelay {
    doc /* Relays AEBS signal frames one way in order with provenance intact. */
    port hmiRelay : HMIFrameRelayPort;
  }

  // Level 2 Logical Architecture root composed by VehicleLogicalSystem.

  #LogicalArchitecture part def VehicleBaseServicesLogicalSystem :> VehicleBaseServicesSystem {
    doc /*
     * Level 2 technology-neutral vehicle base-services logical subsystem.
     * Operating systems, hypervisors, and concrete middleware stacks stay in
     * physical software realization packages.
     */
    port signalAccess : SignalAccessApplicationPort;
    port diagnosticAccess : DiagnosticApplicationPort;
    port lifecycle : LifecycleApplicationPort;
    port health : HealthApplicationPort;
    port update : UpdateApplicationPort;
    port serviceBinding : ServiceBindingApplicationPort;
    port safetyPathObservation : SafetyPathObservationPort;
    port hmiFrameRelayPort : HMIFrameRelayPort;

    part signalTranslator : SignalTranslator;
    part diagnosticProxy : DiagnosticProxy;
    part lifecycleBridge : LifecycleBridge;
    part healthProxy : HealthProxy;
    part updateCoordinator : UpdateCoordinator;
    part serviceBindingManager : ServiceBindingManager;
    part hmiFrameRelay : HMIFrameRelay;
  }

  part vehicleBaseServicesLogicalSystem : VehicleBaseServicesLogicalSystem {
    doc /* Reference usage of VehicleBaseServicesLogicalSystem for views and traces. */
  }

  // Function-to-logical allocations (use :: directly so views draw every part box).

  allocation allocSignalTranslation
    allocate platformSoftwareFunctionalFlow::translateSignal
    to vehicleBaseServicesLogicalSystem::signalTranslator;

  allocation allocDiagnosticProxy
    allocate platformSoftwareFunctionalFlow::proxyDiagnostics
    to vehicleBaseServicesLogicalSystem::diagnosticProxy;

  allocation allocLifecycleBridge
    allocate platformSoftwareFunctionalFlow::coordinateLifecycle
    to vehicleBaseServicesLogicalSystem::lifecycleBridge;

  allocation allocHealthProxy
    allocate platformSoftwareFunctionalFlow::forwardHealth
    to vehicleBaseServicesLogicalSystem::healthProxy;

  allocation allocSafetyPathObservation
    allocate platformSoftwareFunctionalFlow::protectSafetyPath
    to vehicleBaseServicesLogicalSystem::healthProxy;

  allocation allocUpdateCoordinator
    allocate platformSoftwareFunctionalFlow::coordinateUpdate
    to vehicleBaseServicesLogicalSystem::updateCoordinator;

  allocation allocServiceBindingManager
    allocate platformSoftwareFunctionalFlow::bindService
    to vehicleBaseServicesLogicalSystem::serviceBindingManager;

  allocation allocHMIFrameRelay
    allocate platformSoftwareFunctionalFlow::carryAEBSSignalFramesToHMI
    to vehicleBaseServicesLogicalSystem::hmiFrameRelay;

  // Views and concerns (SAF Conceptual Domain).

  concern platformSoftwareLogicalStructureConcern : ConceptualStructureConcern {
    doc /*
     * Which hardware- and middleware-agnostic logical components compose
     * the vehicle platform base-services subsystem?
     */
    subject baseServices : VehicleBaseServicesLogicalSystem;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view platformSoftwareLogicalStructureView {
    viewpoint selectedLogicalStructureViewpoint : SystemStructureDefinitionViewpoint {
      frame platformSoftwareLogicalStructureConcern;
    }
    expose vehicleBaseServicesLogicalSystem;
    expose vehicleBaseServicesLogicalSystem::signalTranslator;
    expose vehicleBaseServicesLogicalSystem::diagnosticProxy;
    expose vehicleBaseServicesLogicalSystem::lifecycleBridge;
    expose vehicleBaseServicesLogicalSystem::healthProxy;
    expose vehicleBaseServicesLogicalSystem::updateCoordinator;
    expose vehicleBaseServicesLogicalSystem::serviceBindingManager;
    expose vehicleBaseServicesLogicalSystem::hmiFrameRelay;
    filter not (@ SysML::AllocationUsage);
    render asTreeDiagram;
  }

  concern platformSoftwareFunctionMappingConcern : ConceptualFunctionMappingConcern {
    doc /*
     * Which logical base-service component owns each platform-software
     * function?
     */
    subject baseServices : VehicleBaseServicesLogicalSystem;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  view platformSoftwareFunctionMappingView : MVD::MatrixView {
    viewpoint selectedFunctionMappingViewpoint : SystemFunctionMappingViewpoint {
      frame platformSoftwareFunctionMappingConcern;
    }
    view :>> rowView {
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
    view :>> columnView {
      expose vehicleBaseServicesLogicalSystem::signalTranslator;
      expose vehicleBaseServicesLogicalSystem::diagnosticProxy;
      expose vehicleBaseServicesLogicalSystem::lifecycleBridge;
      expose vehicleBaseServicesLogicalSystem::healthProxy;
      expose vehicleBaseServicesLogicalSystem::updateCoordinator;
      expose vehicleBaseServicesLogicalSystem::serviceBindingManager;
      expose vehicleBaseServicesLogicalSystem::hmiFrameRelay;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_PlatformSoftwareLogicalArchitecture::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }
}
