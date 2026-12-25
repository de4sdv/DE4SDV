// Link the vehicle's performances to parts of the same logical vehicle.
// The domain packages retain the internal allocations on their reference usages.
package DE4SDV_VehicleFunctionAllocations {
  private import DE4SDV_VehicleFunctionalArchitecture::vehicleCollisionResponse;
  private import DE4SDV_VehicleFunctionalArchitecture::vehiclePathProtection;
  private import DE4SDV_VehicleLogicalArchitecture::vehicleLogicalSystem;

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
}
