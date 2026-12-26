// Vehicle functions during a journey. This breakdown does not select a product.
package DE4SDV_VehicleFunctionalArchitecture {
  private import DE4SDV_VehicleSystem::VehicleSystem;
  private import DE4SDV_AEBSFunctionalArchitecture::VehicleTargetAEBSFunctionalFlow;
  private import DE4SDV_PlatformSoftwareFunctionalArchitecture::ProtectEmergencyInterventionPath;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::ClosedLoopDrivingFunctionalFlow;
  private import DE4SDV_DriverAssistanceFunctionalArchitecture::DriverAssistanceFunctionalFlow;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDMonitoringFunctionalFlow;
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

  // These are candidate behaviors, not steps that every journey must take.
  // The gateway owes the stop on missing commands. The ordered flow alone
  // cannot start applyCommands while commandVehicle remains stalled.
  // Assistance issues one driving command, which can include emergency braking.
  // That command cannot stand as evidence for the independent AEBS path.
  action vehicleClosedLoopDriving : ClosedLoopDrivingFunctionalFlow;
  action vehicleDriverAssistance : DriverAssistanceFunctionalFlow;
  action vehicleODDSupervision : ODDMonitoringFunctionalFlow;

  part def VehicleFunctionalBoundary :> VehicleSystem {
    perform vehicleCollisionResponse;
    perform vehiclePathProtection;
    perform vehicleClosedLoopDriving;
    perform vehicleDriverAssistance;
    perform vehicleODDSupervision;
  }

  // These dependencies identify the operating situation and the request at
  // risk. They neither trigger an intervention nor carry a command.
  dependency responseDuringJourney
    from vehicleCollisionResponse to DE4SDV_VehicleOperationalContext::driveInTraffic;
  dependency protectedRequest
    from vehiclePathProtection to vehicleCollisionResponse::requestBraking;

  dependency closedLoopSituationTrace
    from vehicleClosedLoopDriving to DE4SDV_ClosedLoopDrivingOperationalContext::driveBoundedScenarioClosedLoop;
  dependency assistanceSituationTrace
    from vehicleDriverAssistance to DE4SDV_DriverAssistanceOperationalContext::driverAssistanceStory;
  dependency supervisionSituationTrace
    from vehicleODDSupervision to DE4SDV_ODDMonitoringOperationalContext::oddMonitoringStory;

  // Review highway supervision when the assistance function or its gate
  // receiver changes. The receiver belongs to the ODD context, not to the
  // candidate flow. GAP-ODD-001 covers that integration. The gate controls
  // assistance engagement and disengagement, not AEBS or closed-loop driving.
  dependency supervisedHighwayEngagement
    from vehicleODDSupervision to vehicleDriverAssistance;
  dependency highwayGateConsumer
    from vehicleODDSupervision
    to DE4SDV_ODDMonitoringFunctionalArchitecture::ODDMonitoringSystemProcess::driverAssistanceApplication::oddGateDriverAssistance;

  // Pair the vehicle use with the inherited declaration. The declaration
  // alone cannot distinguish this review from the standalone application.
  dependency reviewDrivingCommand
    from DE4SDV_VehicleSystem::vehicleCommandCoordinationGap
    to vehicleClosedLoopDriving, vehicleClosedLoopDriving::commandVehicle;
  dependency reviewActuationStop
    from DE4SDV_VehicleSystem::vehicleCommandCoordinationGap
    to vehicleClosedLoopDriving, vehicleClosedLoopDriving::applyCommands;
  dependency reviewStopDeadline
    from DE4SDV_VehicleSystem::vehicleCommandCoordinationGap
    to DE4SDV_ClosedLoopDrivingNeedsRequirements::reqStopOnLostCommands;
  dependency reviewAssistanceCommand
    from DE4SDV_VehicleSystem::vehicleCommandCoordinationGap
    to vehicleDriverAssistance, vehicleDriverAssistance::commandVehicle;
  dependency reviewEmergencyRequest
    from DE4SDV_VehicleSystem::vehicleCommandCoordinationGap
    to vehicleCollisionResponse, vehicleCollisionResponse::requestBraking;
  dependency reviewDriverOverride
    from DE4SDV_VehicleSystem::vehicleCommandCoordinationGap
    to vehicleCollisionResponse, vehicleCollisionResponse::evaluateOverride;
  dependency reviewMonitorIsolation
    from DE4SDV_VehicleSystem::vehicleCommandCoordinationGap
    to vehicleODDSupervision,
       DE4SDV_ODDMonitoringNeedsRequirements::reqIssueZeroCommandsToIndependentEmergencyBrakingPath;

  // Presentation is a different decision from command priority. Neither
  // warning request stands in for the other or for a warning to the driver.
  dependency reviewAssistanceWarning
    from DE4SDV_VehicleSystem::vehicleWarningPresentationGap
    to vehicleDriverAssistance, vehicleDriverAssistance::requestWarning;
  dependency reviewEmergencyWarning
    from DE4SDV_VehicleSystem::vehicleWarningPresentationGap
    to vehicleCollisionResponse, vehicleCollisionResponse::requestWarning;
  dependency reviewWarningOrder
    from DE4SDV_VehicleSystem::vehicleWarningPresentationGap
    to DE4SDV_DriverAssistanceNeedsRequirements::reqWarningRequestBeforeEmergencyBraking;
  dependency reviewDriverWarning
    from DE4SDV_VehicleSystem::vehicleWarningPresentationGap
    to DE4SDV_AEBSNeedsRequirements::reqProvideCollisionWarning;

  allocation vehiclePathIsolation
    allocate DE4SDV_PlatformSoftwareNeedsRequirements::reqIsolateSafetyPath
    to vehiclePathProtection;

  concern vehicleFunctionalBehaviorConcern : FunctionalBehaviorConcern {
    doc /* Which vehicle functions control driving, supervise assistance,
         * respond to collision risk and protect the independent emergency braking path? */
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
    expose vehicleClosedLoopDriving;
    expose vehicleDriverAssistance;
    expose vehicleODDSupervision;
    expose vehiclePathIsolation;
    expose DE4SDV_PlatformSoftwareNeedsRequirements::reqIsolateSafetyPath;
    attribute depth = 1;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}
