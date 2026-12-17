// Living Level 2 vehicle platform-software conceptual system context and stories (ADR 0029, ADR 0030).
// Refactor-equivalence provenance: consolidated from INC-MW-002 (BL-MW-010-P12)
// and INC-MW-011 (BL-MW-011-P12) anchored at baseline/pre-mbple-consolidation-2026-12.
// System 1 boundary only; System 2 verification testbeds live in shared-assets/verification/.

package DE4SDV_PlatformSoftwareOperationalContext {
  private import DE4SDV_OperationalContext::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_SYSMODAdapter::*;
  private import DE4SDV_VehicleBaseServicesSystem::*;
  private import SAF_Viewpoints::*;
  private import Views::*;

  // Conceptual exchange items across the platform-software boundary.

  item def ReferenceVehicleSpeedSignal {
    doc /*
     * Reference vehicle speed value exchanged from the vehicle speed provider
     * to non-braking ADAS consumers through platform middleware.
     */
  }

  item def AEBSSignalFrame {
    doc /*
     * Opaque AEBS status frame carried one way from the host ADAS stack to
     * the read-only HMI display in the guest domain.
     */
  }

  item def HealthStatus {
    doc /*
     * Observable health and freshness status of a platform middleware
     * service or signal path.
     */
  }

  item def UpdateNotification {
    doc /*
     * Software update coordination notification exchanged between update
     * management and the platform boundary.
     */
  }

  // External partners and execution domains surrounding VehicleBaseServicesSystem.

  part def ADASApplicationStack :> Stakeholder {
    doc /*
     * Vehicle ADAS application stack consuming platform base services
     * without coupling to a concrete middleware stack.
     */
  }

  part def VehicleSpeedProvider :> Stakeholder {
    doc /*
     * External source publishing reference vehicle speed samples into the
     * platform middleware path.
     */
  }

  part def AEBNode :> Stakeholder {
    doc /*
     * Emergency braking decision node whose velocity input and emergency
     * command path stay isolated from non-safety middleware.
     */
  }

  part def VehicleCommandGate :> Stakeholder {
    doc /*
     * Host vehicle command gate receiving emergency intervention commands
     * directly on the host execution domain.
     */
  }

  part def AAOSSDVHMIApplication :> Stakeholder {
    doc /*
     * Read-only HMI display application running in the AAOS SDV guest domain.
     */
  }

  part def DiagnosticTechnician :> Stakeholder {
    doc /*
     * Service stakeholder querying diagnostic status across the platform
     * boundary.
     */
  }

  part def OTAUpdateCoordinator :> Stakeholder {
    doc /*
     * Update coordinator synchronizing software updates with platform and
     * ADAS application lifecycle states.
     */
  }

  part def HostHypervisor {
    doc /*
     * Host virtualization boundary separating the Linux host execution
     * domain from the AAOS SDV guest execution domain.
     */
  }

  part def LinuxHostExecutionDomain {
    doc /*
     * Linux host execution domain container reused across two-domain
     * operational contexts. Domain actors are composed inside each context
     * usage rather than fixed on the shared definition.
     */
  }

  part def AAOSSDVGuestExecutionDomain {
    doc /*
     * AAOS SDV guest execution domain running under the host hypervisor.
     * Reused across driving, ODD, HMI, and platform-software contexts.
     * Domain-specific guest apps are composed inside each context usage.
     */
  }

  // Conceptual System Context (SAF Conceptual Domain, ADR 0030).

  part platformSoftwareOperationalContext : SystemContext {
    doc /*
     * Conceptual system context of the vehicle platform-software and
     * base-services subsystem. It bounds the platform software against the
     * host ADAS domain, AAOS SDV guest domain, diagnostics, updates, and
     * vehicle occupant.
     */
    part platformSoftware : VehicleBaseServicesSystem :>> systemOfInterest;
    part linuxHost : LinuxHostExecutionDomain {
      part autowareAEBSStack : ADASApplicationStack;
      part vehicleSpeedProvider : VehicleSpeedProvider;
      part aebNode : AEBNode;
      part vehicleCommandGate : VehicleCommandGate;
    }
    part hypervisor : HostHypervisor;
    part aaosSDVGuest : AAOSSDVGuestExecutionDomain {
      part hmiApplication : AAOSSDVHMIApplication;
    }
    part diagnosticTechnician : DiagnosticTechnician;
    part otaCoordinator : OTAUpdateCoordinator;
    part driver : Driver;
  }

  // Operational use cases and scenarios bound to the conceptual context.

  use case def OperatePlatformSoftwareServices :> SYSMODSystemUseCaseBase {
    doc /*
     * Top-level story covering vehicle base services, two-domain signal
     * carriage, degradation handling, and emergency-path isolation.
     */
  }

  use case operatePlatformSoftwareServices : OperatePlatformSoftwareServices {
    doc /*
     * Coordinates signal translation, one-way HMI delivery, diagnostics,
     * lifecycle, health, updates, and safety-path isolation.
     */
    subject platformSoftware : VehicleBaseServicesSystem = platformSoftwareOperationalContext::platformSoftware;
    actor autowareAEBSStack : ADASApplicationStack = platformSoftwareOperationalContext::linuxHost::autowareAEBSStack;
    actor vehicleSpeedProvider : VehicleSpeedProvider = platformSoftwareOperationalContext::linuxHost::vehicleSpeedProvider;
    actor aebNode : AEBNode = platformSoftwareOperationalContext::linuxHost::aebNode;
    actor vehicleCommandGate : VehicleCommandGate = platformSoftwareOperationalContext::linuxHost::vehicleCommandGate;
    actor hmiApplication : AAOSSDVHMIApplication = platformSoftwareOperationalContext::aaosSDVGuest::hmiApplication;
    actor diagnosticTechnician : DiagnosticTechnician = platformSoftwareOperationalContext::diagnosticTechnician;
    actor otaCoordinator : OTAUpdateCoordinator = platformSoftwareOperationalContext::otaCoordinator;
    actor driver : Driver = platformSoftwareOperationalContext::driver;

    include use case <'SC-MW-001'> carryReferenceVehicleSpeedIntoAutoware {
      doc /*
       * Delivers finite reference vehicle speed samples from the provider
       * through middleware to non-braking ADAS velocity consumers.
       */
      subject platformSoftware : VehicleBaseServicesSystem = platformSoftwareOperationalContext::platformSoftware;
      actor vehicleSpeedProvider : VehicleSpeedProvider = platformSoftwareOperationalContext::linuxHost::vehicleSpeedProvider;
      actor autowareAEBSStack : ADASApplicationStack = platformSoftwareOperationalContext::linuxHost::autowareAEBSStack;
    }

    include use case <'SC-MW-002'> showAEBSEventOnHMI {
      doc /*
       * Carries AEBS signal frames one way to the guest HMI while keeping
       * emergency braking commands direct on the Linux host.
       */
      subject platformSoftware : VehicleBaseServicesSystem = platformSoftwareOperationalContext::platformSoftware;
      actor autowareAEBSStack : ADASApplicationStack = platformSoftwareOperationalContext::linuxHost::autowareAEBSStack;
      actor hmiApplication : AAOSSDVHMIApplication = platformSoftwareOperationalContext::aaosSDVGuest::hmiApplication;
      actor driver : Driver = platformSoftwareOperationalContext::driver;
      actor aebNode : AEBNode = platformSoftwareOperationalContext::linuxHost::aebNode;
      actor vehicleCommandGate : VehicleCommandGate = platformSoftwareOperationalContext::linuxHost::vehicleCommandGate;
    }

    include use case <'SC-MW-003'> degradeOnSpeedProviderLoss {
      doc /*
       * Detects missing or stale speed samples and publishes a stale and
       * restored health indication without repeating frozen speed values.
       */
      subject platformSoftware : VehicleBaseServicesSystem = platformSoftwareOperationalContext::platformSoftware;
      actor vehicleSpeedProvider : VehicleSpeedProvider = platformSoftwareOperationalContext::linuxHost::vehicleSpeedProvider;
      actor autowareAEBSStack : ADASApplicationStack = platformSoftwareOperationalContext::linuxHost::autowareAEBSStack;
    }

    include use case <'SC-MW-004'> tolerateUnavailableOrStaleHMIGuest {
      doc /*
       * Discards unsubscribed HMI frames and keeps a stalled or absent guest
       * isolated from the host ADAS stack and emergency path.
       */
      subject platformSoftware : VehicleBaseServicesSystem = platformSoftwareOperationalContext::platformSoftware;
      actor hmiApplication : AAOSSDVHMIApplication = platformSoftwareOperationalContext::aaosSDVGuest::hmiApplication;
      actor autowareAEBSStack : ADASApplicationStack = platformSoftwareOperationalContext::linuxHost::autowareAEBSStack;
      actor aebNode : AEBNode = platformSoftwareOperationalContext::linuxHost::aebNode;
      actor vehicleCommandGate : VehicleCommandGate = platformSoftwareOperationalContext::linuxHost::vehicleCommandGate;
    }

    include use case <'SC-MW-005'> startAndManagePlatformServices {
      doc /*
       * Coordinates startup, service discovery, authenticated binding,
       * lifecycle state transitions, diagnostics, and software updates.
       */
      subject platformSoftware : VehicleBaseServicesSystem = platformSoftwareOperationalContext::platformSoftware;
      actor autowareAEBSStack : ADASApplicationStack = platformSoftwareOperationalContext::linuxHost::autowareAEBSStack;
      actor diagnosticTechnician : DiagnosticTechnician = platformSoftwareOperationalContext::diagnosticTechnician;
      actor otaCoordinator : OTAUpdateCoordinator = platformSoftwareOperationalContext::otaCoordinator;
    }
  }

  // Views and concerns (SAF Conceptual Domain + Operational Story).

  concern platformSoftwareContextConcern : SystemContextConcern {
    doc /*
     * Which external domains, applications, and stakeholders interact with
     * the vehicle platform software across the host and guest boundaries?
     */
    subject platformSoftware : VehicleBaseServicesSystem;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view platformSoftwareContextView {
    viewpoint selectedContextViewpoint : SystemContextDefinitionViewpoint {
      frame platformSoftwareContextConcern;
    }
    expose platformSoftwareOperationalContext;
    expose platformSoftwareOperationalContext::*;
    attribute depth = 2;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }

  concern platformSoftwareStoryConcern : OperationalStoryConcern {
    doc /*
     * Which platform service scenarios govern vehicle signal carriage,
     * one-way HMI delivery, fault degradation, lifecycle, and safety-path
     * isolation?
     */
    subject platformSoftware : VehicleBaseServicesSystem;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view platformSoftwareStoryView {
    viewpoint selectedStoryViewpoint : OperationalStoryViewpoint {
      frame platformSoftwareStoryConcern;
    }
    expose operatePlatformSoftwareServices;
    expose operatePlatformSoftwareServices::*;
    attribute depth = 1;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}
