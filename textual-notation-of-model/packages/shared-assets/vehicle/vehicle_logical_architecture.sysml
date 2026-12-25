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
  private import DE4SDV_VehicleFunctionalArchitecture::vehicleCollisionResponse;
  private import DE4SDV_VehicleFunctionalArchitecture::vehiclePathProtection;
  private import DE4SDV_ADASLogicalArchitecture::ADASLogicalSystem;
  private import DE4SDV_VehicleNetworkLogicalArchitecture::VehicleNetworkLogicalSystem;
  private import DE4SDV_PlatformSoftwareLogicalArchitecture::VehicleBaseServicesLogicalSystem;
  private import DE4SDV_Stakeholders::SystemsEngineer;
  private import DE4SDV_Stakeholders::OpenSourceReviewer;
  private import SAF_Viewpoints::ConceptualStructureConcern;
  private import SAF_Viewpoints::SystemStructureDefinitionViewpoint;
  private import Views::asTreeDiagram;

  part def VehicleLogicalSystem :> VehicleSystem {
    doc /*
     * The vehicle owns the ADAS/AD subsystem alongside the network and
     * base services. ADAS/AD groups the logical components for driving,
     * emergency braking and ODD monitoring.
     * This decomposition selects no software or hardware.
     */
    part adas : ADASLogicalSystem;
    part vehicleNetwork : VehicleNetworkLogicalSystem;
    part vehicleBaseServices : VehicleBaseServicesLogicalSystem;
  }

  part vehicleLogicalSystem : VehicleLogicalSystem {
    doc /*
     * Reference usage of VehicleLogicalSystem for structural view exposure.
     */
  }

  // Assign the vehicle's actions to parts of this vehicle. Each domain keeps
  // its internal allocations on its own reference usages.

  // A warning request does not establish that the driver receives a warning.
  allocation vehicleWarningRequest
    allocate vehicleCollisionResponse.requestWarning
    to vehicleLogicalSystem.adas.vehicleTargetAEBS.warningManagement;

  // AEBS decides and coordinates the request. The logical request expresses
  // intent. It does not specify the handoff to the brakes.
  allocation vehicleInterventionDecision
    allocate vehicleCollisionResponse.requestBraking
    to vehicleLogicalSystem.adas.vehicleTargetAEBS.interventionDecision;
  allocation vehicleInterventionCoordination
    allocate vehicleCollisionResponse.requestBraking
    to vehicleLogicalSystem.adas.vehicleTargetAEBS.emergencyCoordination;

  // The health proxy reports path status. It has no command authority.
  allocation vehicleProtectionObservation
    allocate vehiclePathProtection
    to vehicleLogicalSystem.vehicleBaseServices.healthProxy;

  concern vehicleLogicalStructureConcern : ConceptualStructureConcern {
    doc /*
     * Which logical parts belong to ADAS/AD and which belong directly to the vehicle?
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
    expose vehicleLogicalSystem::adas;
    expose vehicleLogicalSystem::adas::vehicleTargetAEBS;
    expose vehicleLogicalSystem::adas::closedLoopDriving;
    expose vehicleLogicalSystem::adas::driverAssistance;
    expose vehicleLogicalSystem::adas::oddMonitoring;
    filter not (@ SysML::AllocationUsage);
    attribute maxCompartmentEntries = 0;
    render asTreeDiagram;
  }
}
