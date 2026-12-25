// Vehicle-target intervention during a journey. No product selection or deployment.
package DE4SDV_VehicleFunctionalArchitecture {
  private import DE4SDV_VehicleSystem::VehicleSystem;
  private import DE4SDV_AEBSFunctionalArchitecture::VehicleTargetAEBSFunctionalFlow;
  private import DE4SDV_PlatformSoftwareFunctionalArchitecture::ProtectEmergencyInterventionPath;
  private import DE4SDV_Stakeholders::SystemsEngineer;
  private import DE4SDV_Stakeholders::OpenSourceReviewer;
  private import SAF_Viewpoints::FunctionalBehaviorConcern;
  private import SAF_Viewpoints::SystemFunctionalBreakdownStructureViewpoint;
  private import Views::asTreeDiagram;

  // Reuse the AEBS decisions, exchanges and order. The protection action takes
  // health and lifecycle status, not the braking command. Neither action waits
  // for the other in this decomposition.
  action vehicleCollisionResponse : VehicleTargetAEBSFunctionalFlow;
  action vehiclePathProtection : ProtectEmergencyInterventionPath;

  part def VehicleFunctionalBoundary :> VehicleSystem {
    perform vehicleCollisionResponse;
    perform vehiclePathProtection;
  }

  // These dependencies identify the operating situation and the request at
  // risk. They neither trigger an intervention nor carry a command.
  dependency responseDuringJourney
    from vehicleCollisionResponse to DE4SDV_VehicleOperationalContext::driveInTraffic;
  dependency protectedRequest
    from vehiclePathProtection to vehicleCollisionResponse::requestBraking;

  allocation vehiclePathIsolation
    allocate DE4SDV_PlatformSoftwareNeedsRequirements::reqIsolateSafetyPath
    to vehiclePathProtection;

  concern vehicleFunctionalBehaviorConcern : FunctionalBehaviorConcern {
    doc /* Which functions respond to a vehicle ahead and protect the emergency intervention path? */
    subject vehicle : VehicleFunctionalBoundary;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view vehicleFunctionBreakdownView {
    viewpoint vehicleFunctionBreakdownViewpoint : SystemFunctionalBreakdownStructureViewpoint {
      frame vehicleFunctionalBehaviorConcern;
    }
    expose VehicleFunctionalBoundary;
    expose vehicleCollisionResponse;
    expose vehiclePathProtection;
    expose vehiclePathIsolation;
    expose DE4SDV_PlatformSoftwareNeedsRequirements::reqIsolateSafetyPath;
    attribute depth = 1;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}
