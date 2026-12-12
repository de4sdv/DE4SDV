/*
 * Level 1 SAF Physical Domain vehicle root (ADR 0029, ADR 0030).
 *
 * Integrates E/E hardware, platform software and network software.
 * The sensing assembly still combines sensing hardware and software.
 */

package DE4SDV_VehiclePhysicalArchitecture {
  private import DE4SDV_VehicleSystem::VehicleSystem;
  private import DE4SDV_PlatformPhysicalSoftwareRealization::EmbeddedExecutionRuntime;
  private import DE4SDV_PlatformPhysicalSoftwareRealization::PlatformSoftwareRealization;
  private import DE4SDV_VehicleSensingBoundary::VehicleSensingAssembly;
  private import DE4SDV_ExecutionEnvironments::ComputeNode;
  private import DE4SDV_TraceVocabulary::PhysicalEERealization;
  private import DE4SDV_TraceVocabulary::PhysicalSoftwareRealization;
  private import DE4SDV_TraceVocabulary::SoftwareToNodeAssignment;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::CentralComputerNetworkEERealization;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::VehicleNetworkEERealization;
  private import DE4SDV_VehicleNetworkPhysicalSoftwareRealization::EEEmbeddedRuntimeLayer;
  private import DE4SDV_VehicleNetworkPhysicalSoftwareRealization::VehicleNetworkSoftwareRealization;
  private import DE4SDV_Stakeholders::SystemsEngineer;
  private import DE4SDV_Stakeholders::OpenSourceReviewer;
  private import SAF_Viewpoints::PhysicalStructureConcern;
  private import SAF_Viewpoints::PhysicalStructureDefinitionViewpoint;
  private import Views::asTreeDiagram;

  // The shared computer provides the network ports. No board or runtime is selected.
  part def VehicleCentralComputer :> ComputeNode, CentralComputerNetworkEERealization;

  #PhysicalEERealization part def VehicleEERealization {
    part centralComputer : VehicleCentralComputer;
    part vehicleNetworkEERealization : VehicleNetworkEERealization;
    bind vehicleNetworkEERealization.eeCentralComputer = centralComputer;
  }

  part def VehicleEmbeddedRuntime :> EmbeddedExecutionRuntime, EEEmbeddedRuntimeLayer {
    doc /*
     * Joins the platform's embedded runtime role with the network's
     * EEEmbeddedRuntimeLayer contract. Selects no RTOS or hardware board.
     */
  }

  #PhysicalSoftwareRealization part def VehiclePlatformSoftwareRealization :> PlatformSoftwareRealization {
    doc /*
     * Refines the platform's three embedded runtime roles so they satisfy
     * EEEmbeddedRuntimeLayer at vehicle integration level. Keeps centralOS
     * inherited from PlatformSoftwareRealization.
     */
    part :>> actuationZoneRuntime : VehicleEmbeddedRuntime;
    part :>> otherZoneRuntime : VehicleEmbeddedRuntime;
    part :>> actuationRuntime : VehicleEmbeddedRuntime;
  }

  part def VehiclePhysicalSystem :> VehicleSystem {
    doc /*
     * The Level 1 E/E assembly owns the shared central computer and the
     * vehicle network. Platform software supplies the execution layers that
     * the network software references. The S-CORE ingress remains specific
     * to the network candidate, not a platform choice for every vehicle.
     */
    part platformSoftware : VehiclePlatformSoftwareRealization;
    part sensingAssembly : VehicleSensingAssembly;
    part vehicleEERealization : VehicleEERealization;
    part vehicleNetworkSoftwareRealization : VehicleNetworkSoftwareRealization;

    bind vehicleNetworkSoftwareRealization.eeCentralSoftware.eeSwCentralOS
      = platformSoftware.centralOS;
    bind vehicleNetworkSoftwareRealization.eeActuationZoneSoftware.eeSwActZoneRuntime
      = platformSoftware.actuationZoneRuntime;
    bind vehicleNetworkSoftwareRealization.eeOtherZoneSoftware.eeSwOtherZoneRuntime
      = platformSoftware.otherZoneRuntime;
    bind vehicleNetworkSoftwareRealization.eeActuationSoftware.eeSwActRuntime
      = platformSoftware.actuationRuntime;
  }

  part vehiclePhysicalSystem : VehiclePhysicalSystem {
    doc /*
     * Reference usage of VehiclePhysicalSystem for structural view exposure.
     */
  }

  // Cross-domain placement belongs to the vehicle, not to the network or the bench.
  allocation assignCentralOSToCentralComputer : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.centralOS
    to vehiclePhysicalSystem.vehicleEERealization.centralComputer;
  allocation assignActuationZoneRuntimeToController : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.actuationZoneRuntime
    to vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationZoneController;
  allocation assignOtherZoneRuntimeToController : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.otherZoneRuntime
    to vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeOtherZoneController;
  allocation assignActuationRuntimeToECU : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.actuationRuntime
    to vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU;

  allocation eeAssignIdentityServiceToCentral : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.vehicleNetworkSoftwareRealization.eeCentralSoftware.eeNetworkIdentityRecorderService
    to vehiclePhysicalSystem.vehicleEERealization.centralComputer;
  allocation eeAssignGatewayServiceToCentral : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.vehicleNetworkSoftwareRealization.eeCentralSoftware.eeNetworkGatewayService
    to vehiclePhysicalSystem.vehicleEERealization.centralComputer;
  allocation eeAssignBackgroundServiceToCentral : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.vehicleNetworkSoftwareRealization.eeCentralSoftware.eeBackgroundTrafficService
    to vehiclePhysicalSystem.vehicleEERealization.centralComputer;
  allocation eeAssignClockSyncServiceToCentral : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.vehicleNetworkSoftwareRealization.eeCentralSoftware.eeCentralClockSyncService
    to vehiclePhysicalSystem.vehicleEERealization.centralComputer;

  concern vehiclePhysicalStructureConcern : PhysicalStructureConcern {
    doc /*
     * Which assembly owns the central computer and the network, and where
     * do platform and network software sit relative to that assembly?
     */
    subject vehicle : VehiclePhysicalSystem;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view vehiclePhysicalStructureView {
    viewpoint selectedPhysicalStructureViewpoint : PhysicalStructureDefinitionViewpoint {
      frame vehiclePhysicalStructureConcern;
    }

    expose vehiclePhysicalSystem;
    expose vehiclePhysicalSystem::platformSoftware;
    expose vehiclePhysicalSystem::sensingAssembly;
    expose vehiclePhysicalSystem::vehicleEERealization;
    expose vehiclePhysicalSystem::vehicleEERealization::centralComputer;
    expose vehiclePhysicalSystem::vehicleEERealization::vehicleNetworkEERealization;
    expose vehiclePhysicalSystem::vehicleNetworkSoftwareRealization;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    render asTreeDiagram;
  }
}
