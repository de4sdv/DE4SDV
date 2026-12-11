/*
 * Living 150% Level 1 SAF Physical Domain vehicle root (ADR 0029, ADR 0030).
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
  private import DE4SDV_VehicleNetworkPhysicalEERealization::VehicleNetworkEERealization;
  private import DE4SDV_VehicleNetworkPhysicalSoftwareRealization::VehicleNetworkSoftwareRealization;
  private import DE4SDV_Stakeholders::SystemsEngineer;
  private import DE4SDV_Stakeholders::OpenSourceReviewer;
  private import SAF_Viewpoints::PhysicalStructureConcern;
  private import SAF_Viewpoints::PhysicalStructureDefinitionViewpoint;
  private import DefaultViewDefinitions::asTreeDiagram;

  part def VehiclePhysicalSystem :> VehicleSystem {
    doc /*
     * Living 150% SAF Physical Domain vehicle root (ADR 0030). Composes
     * discipline-specific physical realizations (#PhysicalEERealization and
     * #PhysicalSoftwareRealization) alongside transitional mixed-layer
     * platform, sensing, and target-compute assets. Those transitional assets
     * stay here until each splits cleanly into pure E/E hardware versus
     * software realization packages.
     */
    part platformStack : SDVPlatformStack;
    part sensingAssembly : VehicleSensingAssembly;
    part vehicleComputeTarget : VehicleTargetExecutionEnvironment;
    part vehicleNetworkEERealization : VehicleNetworkEERealization;
    part vehicleNetworkSoftwareRealization : VehicleNetworkSoftwareRealization;
  }

  part vehiclePhysicalSystem : VehiclePhysicalSystem {
    doc /*
     * Canonical living 150% physical vehicle realization instance.
     */
  }

  concern vehiclePhysicalStructureConcern : PhysicalStructureConcern {
    doc /*
     * Reviewers need to inspect how VehiclePhysicalSystem composes
     * discipline-specific physical E/E and software realizations alongside
     * transitional shared platform, sensing, and target-compute assets.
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
    expose vehiclePhysicalSystem::vehicleNetworkEERealization;
    expose vehiclePhysicalSystem::vehicleNetworkSoftwareRealization;
    render asTreeDiagram;
  }
}
