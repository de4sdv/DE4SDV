// Whole-vehicle operating situation. Local stories keep their own subjects.
package DE4SDV_VehicleOperationalContext {
  private import DE4SDV_VehicleSystem::VehicleSystem;
  private import DE4SDV_OperationalContext::SystemContext;
  private import DE4SDV_OperationalContext::Driver;
  private import DE4SDV_OperationalContext::RoadEnvironment;
  private import DE4SDV_OperationalContext::OperationalTarget;
  private import DE4SDV_SYSMODAdapter::SYSMODSystemUseCaseBase;
  private import DE4SDV_Stakeholders::SystemsEngineer;
  private import DE4SDV_Stakeholders::OpenSourceReviewer;
  private import SAF_Viewpoints::OperationalContextConcern;
  private import SAF_Viewpoints::OperationalContextDefinitionViewpoint;
  private import SAF_Viewpoints::OperationalStoryConcern;
  private import SAF_Viewpoints::OperationalStoryViewpoint;
  private import Views::asTreeDiagram;

  part vehicleOperationalContext : SystemContext {
    doc /* The driver travels by road. Traffic can be absent.
         * The road environment covers the conditions along the route.
         * The vehicle boundary does not select a driving application. */
    part vehicle : VehicleSystem :>> systemOfInterest;
    part driver : Driver[1] :> actors;
    part roadEnvironment : RoadEnvironment[1] :> actors;
    part traffic : OperationalTarget[0..*] :> actors;
  }

  use case def DriveInTraffic :> SYSMODSystemUseCaseBase {
    subject vehicle : VehicleSystem;
    actor driver : Driver;
    actor roadEnvironment : RoadEnvironment;
    actor traffic : OperationalTarget[0..*];
    attribute redefines ucMotivation = "The driver needs to travel along a road as traffic and road conditions change.";
    attribute redefines ucTrigger = "The driver starts the journey.";
    attribute redefines ucResult = "The driver reaches the destination or ends the journey early.";
    objective {
      doc /* Carry the driver along the route. An encounter with another
           * vehicle can change how the journey continues. */
    }
  }

  use case driveInTraffic : DriveInTraffic {
    doc /* The road can be clear. If the vehicle closes on a slower vehicle
         * in its lane, the driver can slow down or intervene.
         * The collision story distinguishes a risk that warrants a response
         * from an approach that does not. The other stories describe
         * particular driving, supervision and display situations.
         * They are not steps of every journey. */
    subject vehicle = vehicleOperationalContext::vehicle;
    actor driver = vehicleOperationalContext::driver;
    actor roadEnvironment = vehicleOperationalContext::roadEnvironment;
    actor traffic : OperationalTarget[0..*] = vehicleOperationalContext::traffic;
  }

  // Review the journey when any of its source stories changes. These links
  // neither identify actors across contexts nor select features for a product.
  dependency collisionSituation
    from driveInTraffic to DE4SDV_AEBSOperationalContext::vehicleTargetForwardCollisionStory;
  dependency closedLoopSituation
    from driveInTraffic to DE4SDV_ClosedLoopDrivingOperationalContext::driveBoundedScenarioClosedLoop;
  dependency assistanceSituation
    from driveInTraffic to DE4SDV_DriverAssistanceOperationalContext::driverAssistanceStory;
  dependency supervisionSituation
    from driveInTraffic to DE4SDV_ODDMonitoringOperationalContext::oddMonitoringStory;
  dependency displaySituation
    from driveInTraffic to DE4SDV_HmiDisplayOperationalContext::hmiDisplayStory;

  concern vehicleOperationalContextConcern : OperationalContextConcern {
    doc /* Who operates the vehicle and what surrounds it on the road? */
    subject vehicle : VehicleSystem;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view vehicleOperationalContextView {
    viewpoint selectedVehicleSituation : OperationalContextDefinitionViewpoint {
      frame vehicleOperationalContextConcern;
    }
    expose vehicleOperationalContext;
    expose vehicleOperationalContext::*;
    attribute depth = 1;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }

  concern vehicleOperationalStoryConcern : OperationalStoryConcern {
    doc /* Which driving, supervision and display situations can arise during the journey? */
    subject vehicle : VehicleSystem;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view vehicleOperationalStoryView {
    viewpoint selectedVehicleJourney : OperationalStoryViewpoint {
      frame vehicleOperationalStoryConcern;
    }
    expose driveInTraffic;
    expose driveInTraffic::*;
    expose collisionSituation;
    expose closedLoopSituation;
    expose assistanceSituation;
    expose supervisionSituation;
    expose displaySituation;
    expose DE4SDV_AEBSOperationalContext::vehicleTargetForwardCollisionStory;
    expose DE4SDV_ClosedLoopDrivingOperationalContext::driveBoundedScenarioClosedLoop;
    expose DE4SDV_DriverAssistanceOperationalContext::driverAssistanceStory;
    expose DE4SDV_ODDMonitoringOperationalContext::oddMonitoringStory;
    expose DE4SDV_HmiDisplayOperationalContext::hmiDisplayStory;
    attribute depth = 1;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}
