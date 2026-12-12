/*
 * Level 1 SAF Physical Domain vehicle root (ADR 0029, ADR 0030).
 *
 * Assembles anchored #PhysicalEERealization and #PhysicalSoftwareRealization
 * discipline realizations alongside transitional mixed-layer assets until
 * platform-software and adas-ad consolidation split them into pure E/E and
 * software layers.
 */

package DE4SDV_VehiclePhysicalArchitecture {
  private import DE4SDV_VehicleSystem::VehicleSystem;
  private import DE4SDV_SDVPlatformStack::SDVPlatformStack;
  private import DE4SDV_VehicleSensingBoundary::VehicleSensingAssembly;
  private import DE4SDV_ExecutionEnvironments::VehicleTargetExecutionEnvironment;
  private import DE4SDV_ExecutionEnvironments::ComputeNode;
  private import DE4SDV_TraceVocabulary::PhysicalEERealization;
  private import DE4SDV_TraceVocabulary::SoftwareToNodeAssignment;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::CentralComputerNetworkEERealization;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::VehicleNetworkEERealization;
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

  part def VehiclePhysicalSystem :> VehicleSystem {
    doc /*
     * The Level 1 E/E assembly owns the shared central computer and the
     * vehicle network. Network software sits alongside that assembly.
     * The platform, sensing and target environment remain transitional.
     * The target environment does not select hardware for the central computer.
     */
    part platformStack : SDVPlatformStack;
    part sensingAssembly : VehicleSensingAssembly;
    part vehicleComputeTarget : VehicleTargetExecutionEnvironment;
    part vehicleEERealization : VehicleEERealization;
    part vehicleNetworkSoftwareRealization : VehicleNetworkSoftwareRealization;
  }

  part vehiclePhysicalSystem : VehiclePhysicalSystem {
    doc /*
     * Reference usage of VehiclePhysicalSystem for structural view exposure.
     */
  }

  // Cross-domain placement belongs to the vehicle, not to the network or the bench.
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
     * does network software sit relative to that assembly?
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
    expose vehiclePhysicalSystem::platformStack;
    expose vehiclePhysicalSystem::sensingAssembly;
    expose vehiclePhysicalSystem::vehicleComputeTarget;
    expose vehiclePhysicalSystem::vehicleEERealization;
    expose vehiclePhysicalSystem::vehicleEERealization::centralComputer;
    expose vehiclePhysicalSystem::vehicleEERealization::vehicleNetworkEERealization;
    expose vehiclePhysicalSystem::vehicleNetworkSoftwareRealization;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    render asTreeDiagram;
  }
}
