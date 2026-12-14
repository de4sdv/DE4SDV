// Living Level 2 AAOS SDV physical software realization (ADR 0029, ADR 0030).
// Refactor-equivalence provenance: consolidated from INC-MW-008 (BL-MW-010-P12,
// commit b8170f69) anchored at baseline/pre-mbple-consolidation-2026-12 and
// configuration-management/baselines/bl-mw-010-p12.md. System 1 boundary only;
// the System 2 Vehicle.Speed campaign deployment lives in shared-assets/verification/.

package DE4SDV_PlatformAAOSSDVPhysicalSoftwareRealization {
  private import DE4SDV_MethodProcess::SystemToSoftwareSignalMappingCandidate;
  private import DE4SDV_MethodProcess::LogicalToSoftwareSignalMappingRecord;
  private import DE4SDV_MethodProcess::SignalMappingDisposition;
  private import DE4SDV_VehicleBaseServicesSystem::VehicleBaseServicesSystem;
  private import DE4SDV_PlatformSoftwareLogicalArchitecture::*;
  private import DE4SDV_SDVPlatformStack::*;
  private import DE4SDV_AAOSSDVMiddlewareBoundary::*;
  private import DE4SDV_AEBSPhysicalSoftwareRealization::*;
  private import DE4SDV_ROS2Types::*;
  private import DE4SDV_TraceVocabulary::PhysicalSoftwareRealization;
  private import DE4SDV_Stakeholders::*;
  private import COVESA_VSS::**;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  // Semantic and reference source records for the AAOS SDV integration boundary.

  part def COVESAVehicleSpeedSemanticSource {
    doc /*
     * Source ID: COVESA-VSS-VEHICLE-SPEED. Canonical semantic definition for
     * VSS Vehicle.Speed in km/h used across the AAOS and Autoware boundary.
     */
  }

  part def DE4SDVVSSVehicleSpeedAdapterSource {
    doc /*
     * Source ID: DE4SDV-VSS-VEHICLE-SPEED-ADAPTER. Provider-neutral adapter
     * converting VSS Vehicle.Speed in km/h to longitudinal velocity in m/s.
     */
  }

  part def DE4SDVAAOSSDVReferenceInteropBenchSource {
    doc /*
     * Source ID: DE4SDV-AAOS-SDV-REFERENCE-INTEROP-BENCH. Reference VehicleSpeed
     * contract candidate and bounded rehearsal. Not a production OEM service.
     */
  }

  item def DE4SDVReferenceVehicleSpeedPayload {
    doc /*
     * Reference payload slice carrying speed_kmh typed by COVESA VSS
     * Vehicle_Speed in km/h.
     */
    attribute speed_kmh : Vehicle_Speed;
  }

  port def DE4SDVReferenceVehicleSpeedAccessPort :> VehicleSignalAccessPort {
    doc /*
     * Typed AAOS-side access port for the reference vehicle-speed payload.
     * Production VSIDL service bindings remain open under GAP-MW-025.
     */
    inout item vehicleSpeed : DE4SDVReferenceVehicleSpeedPayload redefines vehicleSignals;
  }

  // Physical software client roles and adapter ports.

  part def SignalAccessClient {
    doc /* Candidate physical software client for vehicle signal access. */
    port vehicleSignal : VehicleSignalAccessPort;
  }

  part def DiagnosticAccessClient {
    doc /* Candidate physical software client for diagnostic status access. */
    port diagnostics : DiagnosticAccessPort;
  }

  part def LifecycleClient {
    doc /* Candidate physical software client for lifecycle coordination. */
    port lifecycle : LifecycleCoordinationPort;
  }

  part def HealthClient {
    doc /* Candidate physical software client for health status forwarding. */
    port health : HealthStatusPort;
  }

  part def UpdateClient {
    doc /* Candidate physical software client for update coordination. */
    port update : UpdateCoordinationPort;
  }

  part def ServiceDiscoveryClient {
    doc /* Candidate physical software client for service discovery and binding. */
    port discovery : ServiceDiscoveryPort;
  }

  port def VelocityReportPublication :> ROS2TopicPublication {
    out item velocityReport : VelocityReportMessage redefines payload;
  }

  part def AutowareToAAOSSDVAdapterPhysical :> AutowareToAAOSSDVAdapter {
    doc /*
     * Physical adapter specialization linking logical service ports, AAOS SDV
     * service ports, and Autoware ROS 2 velocity, state, and diagnostic ports.
     */
    port applicationSignal : SignalAccessApplicationPort;
    port applicationDiagnostics : DiagnosticApplicationPort;
    port applicationLifecycle : LifecycleApplicationPort;
    port applicationHealth : HealthApplicationPort;
    port applicationUpdate : UpdateApplicationPort;
    port applicationDiscovery : ServiceBindingApplicationPort;

    port aaosSignal : DE4SDVReferenceVehicleSpeedAccessPort;
    port aaosDiagnostics : DiagnosticAccessPort;
    port aaosLifecycle : LifecycleCoordinationPort;
    port aaosHealth : HealthStatusPort;
    port aaosUpdate : UpdateCoordinationPort;
    port aaosDiscovery : ServiceDiscoveryPort;

    port ros2VelocityOut : VelocityReportPublication {
      doc /* Adapter publication to Autoware topic /vehicle/status/velocity_status. */
    }
    port ros2AutowareStateIn : AutowareStateSubscription {
      doc /* Autoware state subscription on /autoware/state. */
    }
    port ros2DiagnosticsOut : DiagnosticPublication {
      doc /* Autoware diagnostic publication on /diagnostics. */
    }
  }

  part def AutowareRos2TopicBoundary {
    doc /*
     * Autoware-facing ROS 2 topic boundary for the wired velocity-report path.
     * Remaining state and diagnostic bindings stay open under GAP-MW-025.
     */
    port velocityReportIn : VelocityReportSubscription;
  }

  #PhysicalSoftwareRealization part def AAOSSDVIntegrationSoftwareRealization :> VehicleBaseServicesSystem {
    doc /*
     * System 1 AAOS SDV integration software realization. It references the
     * derived adapter and SDV Core boundary owned by the configured product
     * stack without owning them twice.
     */
    ref part adapter : AutowareToAAOSSDVAdapterPhysical;
    ref part aaosSdvBoundary : SDVCoreBoundary;
    part autowareRos2Boundary : AutowareRos2TopicBoundary;
    part signalAccessClient : SignalAccessClient;
    part diagnosticAccessClient : DiagnosticAccessClient;
    part lifecycleClient : LifecycleClient;
    part healthClient : HealthClient;
    part updateClient : UpdateClient;
    part serviceDiscoveryClient : ServiceDiscoveryClient;

    connection aaosVehicleSpeedToAdapter
      connect aaosSdvBoundary.vehicleSignalAccessOut to adapter.aaosSignal;
    connection adapterToAutowareVelocityReport
      connect adapter.ros2VelocityOut to autowareRos2Boundary.velocityReportIn;

    flow aaosVehicleSpeedToAdapterPayload
      from aaosSdvBoundary.vehicleSignalAccessOut.vehicleSignals
      to adapter.aaosSignal.vehicleSpeed;

    flow adapterToAutowareVelocityReportPayload
      from adapter.ros2VelocityOut.velocityReport
      to autowareRos2Boundary.velocityReportIn.velocityReport;
  }

  part def AAOSSDVSemanticSourceSet {
    doc /* Semantic and reference contract records traced by the AAOS SDV path. */
    ref part vssVehicleSpeedSource : COVESAVehicleSpeedSemanticSource;
    ref part de4sdvVehicleSpeedAdapterSource : DE4SDVVSSVehicleSpeedAdapterSource;
    ref part referenceInteropBenchSource : DE4SDVAAOSSDVReferenceInteropBenchSource;
  }

  part aaosSdvIntegrationSoftware : AAOSSDVIntegrationSoftwareRealization {
    doc /* Reference usage of AAOSSDVIntegrationSoftwareRealization for views and traces. */
  }

  part aaosSdvSemanticSources : AAOSSDVSemanticSourceSet {
    doc /* Reference usage of AAOS SDV semantic and adapter contract sources. */
  }

  // Logical-to-physical allocations and system-to-software signal mapping.

  allocation def LogicalToPhysicalSoftwareCandidate {
    doc /* Candidate logical-to-physical allocation with no deployment claim. */
  }

  metadata def AdapterExchangeExcluded {
    doc /* View filter tag excluding non-wired candidate paths from exchange views. */
  }

  allocation signalTranslatorCandidate : LogicalToPhysicalSoftwareCandidate
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::signalTranslator
    to aaosSdvIntegrationSoftware::signalAccessClient;

  #AdapterExchangeExcluded allocation vehicleSpeedSystemToSoftwareSignalCandidate : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::signalTranslator
    to aaosSdvIntegrationSoftware::adapter::aaosSignal::vehicleSpeed {
    item <'MAP-MW-AAOS-VEHICLE-SPEED'> aaosVehicleSpeedMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Maps VSS Vehicle.Speed in km/h from the AAOS SDV reference signal port
       * to longitudinal_velocity in m/s on the Autoware ROS 2 boundary.
       */
      attribute :>> semanticSource = "COVESA VSS Vehicle.Speed (km/h); DE4SDVReferenceVehicleSpeedPayload.speed_kmh typed by Vehicle_Speed";
      attribute :>> softwareContractArtifact = "in: de4sdv.reference.vehicle_speed VSIDL candidate; out: ROS 2 topic /vehicle/status/velocity_status";
      attribute :>> softwareContractMessage = "in: VehicleSpeed protobuf candidate; out: autoware_vehicle_msgs/msg/VelocityReport";
      attribute :>> softwareContractField = "in: speed_kmh; out: longitudinal_velocity";
      attribute :>> dataTypeAndUnit = "in: Vehicle_Speed (km/h); out: float32 longitudinal_velocity (m/s)";
      attribute :>> timingQualityAndState = "bounded rehearsal exercised valid samples, non-finite rejection, and 5 s stale watchdog";
      attribute :>> transformationRule = "longitudinal_velocity = speed_kmh / 3.6; non-finite samples withheld";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "pin production VSIDL service contract and target cross-domain transport (GAP-MW-025, GAP-MW-026)";
      attribute :>> evidenceOrGap = "retained bounded bench evidence E-MW-011..E-MW-014 (BL-MW-010-P12, commit b8170f69); open GAP-MW-025, GAP-MW-026, GAP-MW-027";
    }
  }

  allocation diagnosticProxyCandidate : LogicalToPhysicalSoftwareCandidate
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::diagnosticProxy
    to aaosSdvIntegrationSoftware::diagnosticAccessClient;

  allocation lifecycleBridgeCandidate : LogicalToPhysicalSoftwareCandidate
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::lifecycleBridge
    to aaosSdvIntegrationSoftware::lifecycleClient;

  allocation healthProxyCandidate : LogicalToPhysicalSoftwareCandidate
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::healthProxy
    to aaosSdvIntegrationSoftware::healthClient;

  allocation updateCoordinatorCandidate : LogicalToPhysicalSoftwareCandidate
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::updateCoordinator
    to aaosSdvIntegrationSoftware::updateClient;

  allocation serviceBindingManagerCandidate : LogicalToPhysicalSoftwareCandidate
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::serviceBindingManager
    to aaosSdvIntegrationSoftware::serviceDiscoveryClient;

  #AdapterExchangeExcluded allocation diagnosticAccessSystemToSoftwareSignalCandidate : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::diagnosticProxy
    to aaosSdvIntegrationSoftware::diagnosticAccessClient.diagnostics {
    item <'MAP-MW-AAOS-DIAGNOSTICS'> aaosDiagnosticsMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /* Deferred diagnostic status mapping across the AAOS SDV boundary. */
      attribute :>> semanticSource = "platform boundary diagnostic status; diagnostic exchange, not a VSS vehicle signal";
      attribute :>> softwareContractArtifact = "deferred AAOS SDV diagnostic VSIDL and ROS 2 /diagnostics contract";
      attribute :>> softwareContractMessage = "deferred diagnostic status message; out: diagnostic_msgs/msg/DiagnosticArray";
      attribute :>> softwareContractField = "deferred boundary diagnostic status fields";
      attribute :>> dataTypeAndUnit = "status level and key-value diagnostics; no unit";
      attribute :>> timingQualityAndState = "deferred beyond BL-MW-010-P12";
      attribute :>> transformationRule = "deferred until production VSIDL diagnostic service binding is pinned";
      attribute :>> disposition = SignalMappingDisposition::deferred;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "pin production AAOS SDV diagnostic service contract (GAP-MW-025)";
      attribute :>> evidenceOrGap = "open GAP-MW-025; no runtime interoperability claim";
    }
  }

  #AdapterExchangeExcluded allocation lifecycleSystemToSoftwareSignalCandidate : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::lifecycleBridge
    to aaosSdvIntegrationSoftware::lifecycleClient.lifecycle {
    item <'MAP-MW-AAOS-LIFECYCLE'> aaosLifecycleMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /* Deferred lifecycle coordination mapping across the AAOS SDV boundary. */
      attribute :>> semanticSource = "platform integration lifecycle state; coordination signal, not a VSS vehicle signal";
      attribute :>> softwareContractArtifact = "deferred AAOS SDV lifecycle VSIDL and ROS 2 /autoware/state contract";
      attribute :>> softwareContractMessage = "deferred lifecycle event and power-state message";
      attribute :>> softwareContractField = "deferred lifecycle state transition fields";
      attribute :>> dataTypeAndUnit = "discrete lifecycle state enumeration; no unit";
      attribute :>> timingQualityAndState = "deferred beyond BL-MW-010-P12";
      attribute :>> transformationRule = "deferred until lifecycle transition ordering is pinned";
      attribute :>> disposition = SignalMappingDisposition::deferred;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "pin lifecycle transition ordering and AAOS SDV binding (GAP-MW-028)";
      attribute :>> evidenceOrGap = "open GAP-MW-025 and GAP-MW-028; no runtime interoperability claim";
    }
  }

  #AdapterExchangeExcluded allocation updateSystemToSoftwareSignalCandidate : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::updateCoordinator
    to aaosSdvIntegrationSoftware::updateClient.update {
    item <'MAP-MW-AAOS-UPDATE'> aaosUpdateMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /* Deferred software-update coordination mapping across the AAOS SDV boundary. */
      attribute :>> semanticSource = "software update coordination status; lifecycle metadata, not a VSS vehicle signal";
      attribute :>> softwareContractArtifact = "deferred AAOS SDV update coordination service contract";
      attribute :>> softwareContractMessage = "deferred update command and status message";
      attribute :>> softwareContractField = "deferred update coordination state fields";
      attribute :>> dataTypeAndUnit = "discrete update coordination state; no unit";
      attribute :>> timingQualityAndState = "deferred beyond BL-MW-010-P12";
      attribute :>> transformationRule = "deferred until OTA and lifecycle coordination contract is pinned";
      attribute :>> disposition = SignalMappingDisposition::deferred;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "pin update coordination contract with ADAS lifecycle (GAP-MW-028)";
      attribute :>> evidenceOrGap = "open GAP-MW-028; no runtime interoperability claim";
    }
  }

  #AdapterExchangeExcluded allocation serviceDiscoverySystemToSoftwareSignalCandidate : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::serviceBindingManager
    to aaosSdvIntegrationSoftware::serviceDiscoveryClient.discovery {
    item <'MAP-MW-AAOS-DISCOVERY'> aaosServiceDiscoveryMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /* Deferred service discovery and binding mapping across the AAOS SDV boundary. */
      attribute :>> semanticSource = "service discovery and authentication decision; binding control, not a VSS vehicle signal";
      attribute :>> softwareContractArtifact = "deferred AAOS SDV service discovery and trust-boundary contract";
      attribute :>> softwareContractMessage = "deferred discovery query, result, and authorization decision";
      attribute :>> softwareContractField = "deferred peer identity and service endpoint fields";
      attribute :>> dataTypeAndUnit = "endpoint identity and authorization decision; no unit";
      attribute :>> timingQualityAndState = "deferred beyond BL-MW-010-P12";
      attribute :>> transformationRule = "deferred until production provider binding and trust boundary are pinned";
      attribute :>> disposition = SignalMappingDisposition::deferred;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "define trust boundary and discovery binding contract (GAP-MW-012, GAP-MW-025)";
      attribute :>> evidenceOrGap = "open GAP-MW-012 and GAP-MW-025; no security or interoperability claim";
    }
  }

  #AdapterExchangeExcluded allocation healthSystemToSoftwareSignalCandidate : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::healthProxy
    to aaosSdvIntegrationSoftware::healthClient.health {
    item <'MAP-MW-AAOS-HEALTH'> aaosHealthMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /* Candidate AAOS SDV speed-path freshness and health mapping (E-MW-014). */
      attribute :>> semanticSource = "forwarded speed-path health disposition (DiagnosticArray OK or STALE); diagnostic status, not a VSS vehicle signal";
      attribute :>> softwareContractArtifact = "ROS 2 topic /vehicle/status/velocity_status_health (BL-MW-010-P12 E-MW-014)";
      attribute :>> softwareContractMessage = "diagnostic_msgs/msg/DiagnosticArray";
      attribute :>> softwareContractField = "status[].level (OK or STALE)";
      attribute :>> dataTypeAndUnit = "discrete diagnostic status level; no unit";
      attribute :>> timingQualityAndState = "bounded bench freshness watchdog; production AAOS health service open";
      attribute :>> transformationRule = "stale speed source emits STALE; resumed finite source emits OK";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bind production AAOS SDV health service and re-verify (GAP-MW-025)";
      attribute :>> evidenceOrGap = "retained bounded baseline BL-MW-010-P12 (E-MW-014); open GAP-MW-025";
    }
  }

  // Candidate boundary and semantic traces.

  dependency aaosBoundaryCandidateForSignalAccess
    from aaosSdvIntegrationSoftware::signalAccessClient
    to aaosSdvIntegrationSoftware::aaosSdvBoundary::vsidlMiddleware;
  dependency aaosBoundaryCandidateForDiagnostics
    from aaosSdvIntegrationSoftware::diagnosticAccessClient
    to aaosSdvIntegrationSoftware::aaosSdvBoundary::diagnostics;
  dependency aaosBoundaryCandidateForLifecycle
    from aaosSdvIntegrationSoftware::lifecycleClient
    to aaosSdvIntegrationSoftware::aaosSdvBoundary::lifecycleManager;
  dependency aaosBoundaryCandidateForHealth
    from aaosSdvIntegrationSoftware::healthClient
    to aaosSdvIntegrationSoftware::aaosSdvBoundary::healthMonitor;
  dependency aaosBoundaryCandidateForUpdates
    from aaosSdvIntegrationSoftware::updateClient
    to aaosSdvIntegrationSoftware::aaosSdvBoundary::updateManager;
  dependency aaosBoundaryCandidateForDiscovery
    from aaosSdvIntegrationSoftware::serviceDiscoveryClient
    to aaosSdvIntegrationSoftware::aaosSdvBoundary::serviceDiscovery;

  #AdapterExchangeExcluded dependency adapterSignalMapping
    from aaosSdvIntegrationSoftware::adapter::applicationSignal
    to aaosSdvIntegrationSoftware::adapter::aaosSignal;
  #AdapterExchangeExcluded dependency adapterDiagnosticMapping
    from aaosSdvIntegrationSoftware::adapter::applicationDiagnostics
    to aaosSdvIntegrationSoftware::adapter::aaosDiagnostics;
  #AdapterExchangeExcluded dependency adapterLifecycleMapping
    from aaosSdvIntegrationSoftware::adapter::applicationLifecycle
    to aaosSdvIntegrationSoftware::adapter::aaosLifecycle;
  #AdapterExchangeExcluded dependency adapterHealthMapping
    from aaosSdvIntegrationSoftware::adapter::applicationHealth
    to aaosSdvIntegrationSoftware::adapter::aaosHealth;
  #AdapterExchangeExcluded dependency adapterUpdateMapping
    from aaosSdvIntegrationSoftware::adapter::applicationUpdate
    to aaosSdvIntegrationSoftware::adapter::aaosUpdate;
  #AdapterExchangeExcluded dependency adapterDiscoveryMapping
    from aaosSdvIntegrationSoftware::adapter::applicationDiscovery
    to aaosSdvIntegrationSoftware::adapter::aaosDiscovery;

  dependency vsidlSignalToROS2Velocity
    from aaosSdvIntegrationSoftware::adapter::aaosSignal::vehicleSpeed
    to aaosSdvIntegrationSoftware::adapter::ros2VelocityOut;
  #AdapterExchangeExcluded dependency ros2AutowareStateToVSIDLLifecycle
    from aaosSdvIntegrationSoftware::adapter::ros2AutowareStateIn
    to aaosSdvIntegrationSoftware::adapter::aaosLifecycle;
  #AdapterExchangeExcluded dependency vsidlDiagnosticsToROS2Diagnostics
    from aaosSdvIntegrationSoftware::adapter::aaosDiagnostics
    to aaosSdvIntegrationSoftware::adapter::ros2DiagnosticsOut;

  dependency vehicleSpeedSemanticTrace
    from aaosSdvIntegrationSoftware::adapter::aaosSignal::vehicleSpeed
    to aaosSdvSemanticSources::vssVehicleSpeedSource;
  dependency de4sdvAdapterImplementationTrace
    from aaosSdvIntegrationSoftware::adapter
    to aaosSdvSemanticSources::de4sdvVehicleSpeedAdapterSource;
  dependency referenceInteropBenchTrace
    from aaosSdvIntegrationSoftware::adapter
    to aaosSdvSemanticSources::referenceInteropBenchSource;

  // Views and concerns (SAF Physical Domain).

  concern platformAAOSSDVStructureConcern : PhysicalStructureConcern {
    doc /*
     * Which adapter, AAOS SDV boundary, ROS 2 topic boundary, and client
     * roles form the AAOS SDV software integration realization?
     */
    subject realization : AAOSSDVIntegrationSoftwareRealization;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder softwareDeveloper : SoftwareDeveloper;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view platformAAOSSDVStructureView {
    viewpoint selectedStructureViewpoint : PhysicalStructureDefinitionViewpoint {
      frame platformAAOSSDVStructureConcern;
    }
    expose aaosSdvIntegrationSoftware;
    expose aaosSdvIntegrationSoftware::adapter;
    expose aaosSdvIntegrationSoftware::aaosSdvBoundary;
    expose aaosSdvIntegrationSoftware::autowareRos2Boundary;
    expose aaosSdvIntegrationSoftware::signalAccessClient;
    expose aaosSdvIntegrationSoftware::diagnosticAccessClient;
    expose aaosSdvIntegrationSoftware::lifecycleClient;
    expose aaosSdvIntegrationSoftware::healthClient;
    expose aaosSdvIntegrationSoftware::updateClient;
    expose aaosSdvIntegrationSoftware::serviceDiscoveryClient;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    render asTreeDiagram;
  }

  concern platformAAOSSDVAdapterExchangeConcern : PhysicalInternalExchangeConcern {
    doc /*
     * Which wired vehicle-speed exchanges connect the AAOS SDV service port,
     * the adapter, and the Autoware ROS 2 velocity boundary?
     */
    subject realization : AAOSSDVIntegrationSoftwareRealization;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view platformAAOSSDVAdapterExchangeView {
    viewpoint selectedAdapterExchangeViewpoint : PhysicalInternalExchangeViewpoint {
      frame platformAAOSSDVAdapterExchangeConcern;
    }
    expose aaosSdvIntegrationSoftware::adapter;
    expose aaosSdvIntegrationSoftware::adapter::**;
    expose aaosSdvIntegrationSoftware::aaosSdvBoundary;
    expose aaosSdvIntegrationSoftware::autowareRos2Boundary;
    expose aaosSdvIntegrationSoftware::autowareRos2Boundary::*;
    filter not (@ AdapterExchangeExcluded);
    filter not (@ SysML::AllocationUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    attribute showInheritedRows = false;
    attribute maxCompartmentEntries = 0;
    render asInterconnectionDiagram;
  }

  concern platformAAOSSDVLogicalMappingConcern : PhysicalLogicalMappingConcern {
    doc /*
     * Which AAOS SDV physical software clients and signal endpoints realize
     * the logical platform base-service components?
     */
    subject realization : AAOSSDVIntegrationSoftwareRealization;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  view platformAAOSSDVLogicalMappingView : MVD::MatrixView {
    viewpoint selectedLogicalMappingViewpoint : PhysicalLogicalMappingViewpoint {
      frame platformAAOSSDVLogicalMappingConcern;
    }
    view :>> rowView {
      expose DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::signalTranslator;
      expose DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::diagnosticProxy;
      expose DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::lifecycleBridge;
      expose DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::healthProxy;
      expose DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::updateCoordinator;
      expose DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::serviceBindingManager;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose aaosSdvIntegrationSoftware::signalAccessClient;
      expose aaosSdvIntegrationSoftware::diagnosticAccessClient;
      expose aaosSdvIntegrationSoftware::lifecycleClient;
      expose aaosSdvIntegrationSoftware::healthClient;
      expose aaosSdvIntegrationSoftware::updateClient;
      expose aaosSdvIntegrationSoftware::serviceDiscoveryClient;
      expose aaosSdvIntegrationSoftware::adapter::aaosSignal::vehicleSpeed;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_PlatformAAOSSDVPhysicalSoftwareRealization::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }
}
