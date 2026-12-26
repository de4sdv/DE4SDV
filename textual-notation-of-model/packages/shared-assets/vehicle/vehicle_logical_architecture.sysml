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
  private import DE4SDV_VehicleFunctionalArchitecture::vehicleClosedLoopDriving;
  private import DE4SDV_VehicleFunctionalArchitecture::vehicleDriverAssistance;
  private import DE4SDV_VehicleFunctionalArchitecture::vehicleODDSupervision;
  private import DE4SDV_ADASLogicalArchitecture::ADASLogicalSystem;
  private import DE4SDV_AEBSLogicalArchitecture::AEBSResponsibility;
  private import DE4SDV_ClosedLoopDrivingLogicalArchitecture::ClosedLoopDrivingResponsibility;
  private import DE4SDV_DriverAssistanceLogicalArchitecture::DriverAssistanceResponsibility;
  private import DE4SDV_ODDMonitoringLogicalArchitecture::ODDMonitoringResponsibility;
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
     * The vehicle assignments use the parts of this logical system.
     */
  }

  // ADAS groups the parts for this response. AEBS owns the decisions and
  // allocates the subactions. A request does not establish delivery or actuation.
  allocation vehicleCollisionAssignment : AEBSResponsibility
    allocate vehicleCollisionResponse to vehicleLogicalSystem.adas.vehicleTargetAEBS {
    ref part groupedByAdas references vehicleLogicalSystem.adas;
  }

  // For this observation only, base services groups the reporting part.
  // The health proxy reports path status. It has no command authority.
  allocation vehicleProtectionObservation
    allocate vehiclePathProtection
    to vehicleLogicalSystem.vehicleBaseServices.healthProxy {
    ref part groupedByServices references vehicleLogicalSystem.vehicleBaseServices;
  }

  // Each optional subsystem owns its result when present. ADAS/AD does not
  // arbitrate the requests. These assignments do not select a configuration.
  allocation vehicleDrivingAssignment : ClosedLoopDrivingResponsibility
    allocate vehicleClosedLoopDriving to vehicleLogicalSystem.adas.closedLoopDriving {
    ref part groupedByAdas references vehicleLogicalSystem.adas;
  }

  allocation vehicleAssistanceAssignment : DriverAssistanceResponsibility
    allocate vehicleDriverAssistance to vehicleLogicalSystem.adas.driverAssistance {
    ref part groupedByAdas references vehicleLogicalSystem.adas;
  }

  allocation vehicleSupervisionAssignment : ODDMonitoringResponsibility
    allocate vehicleODDSupervision to vehicleLogicalSystem.adas.oddMonitoring {
    ref part groupedByAdas references vehicleLogicalSystem.adas;
  }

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

    // Show each role under its owner. The type of adas links the two trees.
    expose VehicleLogicalSystem;
    expose VehicleLogicalSystem::vehicleNetwork;
    expose VehicleLogicalSystem::vehicleBaseServices;
    expose VehicleLogicalSystem::adas;
    expose DE4SDV_ADASLogicalArchitecture::ADASLogicalSystem;
    expose DE4SDV_ADASLogicalArchitecture::ADASLogicalSystem::vehicleTargetAEBS;
    expose DE4SDV_ADASLogicalArchitecture::ADASLogicalSystem::closedLoopDriving;
    expose DE4SDV_ADASLogicalArchitecture::ADASLogicalSystem::driverAssistance;
    expose DE4SDV_ADASLogicalArchitecture::ADASLogicalSystem::oddMonitoring;
    filter not (@ SysML::AllocationUsage);
    attribute maxCompartmentEntries = 0;
    render asTreeDiagram;
  }
}
