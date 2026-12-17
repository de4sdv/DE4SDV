/*
 * Level 1 Logical Reference Architecture root (ADR 0029, ADR 0030).
 *
 * Composes only Level 2 hardware- and platform-agnostic logical vehicle
 * domains. Operating systems, hypervisors, middleware implementations, compute
 * nodes, execution environments, and E/E hardware stay in physical realization
 * packages.
 */

package DE4SDV_VehicleLogicalArchitecture {
  private import DE4SDV_VehicleSystem::VehicleSystem;
  private import DE4SDV_VehicleNetworkLogicalArchitecture::VehicleNetworkLogicalSystem;
  private import DE4SDV_PlatformSoftwareLogicalArchitecture::VehicleBaseServicesLogicalSystem;
  private import DE4SDV_Stakeholders::SystemsEngineer;
  private import DE4SDV_Stakeholders::OpenSourceReviewer;
  private import SAF_Viewpoints::ConceptualStructureConcern;
  private import SAF_Viewpoints::SystemStructureDefinitionViewpoint;
  private import Views::asTreeDiagram;

  part def VehicleLogicalSystem :> VehicleSystem {
    doc /*
     * Level 1 Logical Reference Architecture root (SAF Conceptual Domain).
     * Composes Level 2 hardware- and platform-agnostic logical vehicle domains
     * only. Additional Level 2 domains join as they consolidate into
     * shared-assets/.
     */
    part vehicleNetwork : VehicleNetworkLogicalSystem;
    part vehicleBaseServices : VehicleBaseServicesLogicalSystem;
  }

  part vehicleLogicalSystem : VehicleLogicalSystem {
    doc /*
     * Reference usage of VehicleLogicalSystem for structural view exposure.
     */
  }

  concern vehicleLogicalStructureConcern : ConceptualStructureConcern {
    doc /*
     * Reviewers need to inspect the hardware-agnostic Level 1 logical vehicle
     * root and its Level 2 subsystem composition boundary.
     */
    subject vehicle : VehicleLogicalSystem;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view vehicleLogicalStructureView {
    viewpoint selectedLogicalStructureViewpoint : SystemStructureDefinitionViewpoint {
      frame vehicleLogicalStructureConcern;
    }

    expose vehicleLogicalSystem;
    expose vehicleLogicalSystem::vehicleNetwork;
    expose vehicleLogicalSystem::vehicleBaseServices;
    render asTreeDiagram;
  }
}
