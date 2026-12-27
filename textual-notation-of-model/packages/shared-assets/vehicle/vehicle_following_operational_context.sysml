package DE4SDV_VehicleFollowingOperationalContext {
  private import ScalarValues::Boolean;
  private import DE4SDV_VehicleSystem::VehicleSystem;
  private import DE4SDV_OperationalContext::SystemContext;
  private import DE4SDV_OperationalContext::Driver;
  private import DE4SDV_OperationalContext::RoadEnvironment;
  private import DE4SDV_OperationalContext::VehicleTarget;
  private import DE4SDV_SYSMODAdapter::SYSMODSystemUseCaseBase;
  private import DE4SDV_Stakeholders::RoadUser;
  private import DE4SDV_Stakeholders::VehicleOccupant;
  private import DE4SDV_Stakeholders::SystemsEngineer;
  private import SAF_Viewpoints::OperationalCapabilityConcern;
  private import SAF_Viewpoints::OperationalContextConcern;
  private import SAF_Viewpoints::OperationalContextDefinitionViewpoint;
  private import SAF_Viewpoints::OperationalStoryConcern;
  private import SAF_Viewpoints::OperationalStoryViewpoint;
  private import Views::asTreeDiagram;

  part followingContext : SystemContext {
    doc /* Unlike a general journey, this encounter has one specific car ahead in the same lane.
         * The driver supervises the journey. The lane constrains both cars' paths.
         * The lead car changes the available space. It sends no clearance signal. */
    part vehicle : VehicleSystem :>> systemOfInterest;
    part driver : Driver[1] :> actors;
    part road : RoadEnvironment[1] :> actors;
    part leadCar : VehicleTarget[1] :> actors;
  }

  enum def LeadCarMotion {
    doc /* Alternatives over the same interval after slowing. These describe the road,
         * not information that the vehicle necessarily has. */
    staysInPath;
    continuesAlongLane;
    movesThenStopsInPath;
  }

  use case def TravelBehindLeadCar :> SYSMODSystemUseCaseBase {
    subject vehicle : VehicleSystem;
    actor driver : Driver;
    actor road : RoadEnvironment;
    actor leadCar : VehicleTarget;
    attribute leadMotion : LeadCarMotion[1];
    attribute priorEmergencyBrakeRequest : Boolean[1];
    attribute redefines ucMotivation = "The driver wants to continue the trip without putting anyone in the path at risk.";
    attribute redefines ucTrigger = "The vehicle slows behind a car that the driving application still reports in its lane.";
    attribute redefines ucResult = "The driver experiences continued slowing, a wait or renewed progress behind the lead car.";
    objective {
      doc /* Protect people in both cars and avoid unnecessary delay when there is room to proceed. */
    }
  }

  use case followingStory : TravelBehindLeadCar {
    doc /* Begin while the application still reports the lead car. Compare each alternative
         * both with and without an earlier emergency brake request. The vehicle need not stop.
         * The application then stops reporting the car. The car can remain stationary ahead,
         * move away along the lane or move and stop again in the path.
         * The same report history fits all three. Neither a missing report nor initial movement
         * establishes enough space to proceed. No alternative selects a vehicle response. */
    subject vehicle = followingContext::vehicle;
    actor driver = followingContext::driver;
    actor road = followingContext::road;
    actor leadCar = followingContext::leadCar;
  }

  // Review this encounter if the journey or the vehicle's coordination question changes.
  dependency journeyContext from followingStory to DE4SDV_VehicleOperationalContext::driveInTraffic;
  dependency coordinationQuestion from followingStory to DE4SDV_VehicleSystem::vehicleCommandCoordinationGap;

  concern followingContextConcern : OperationalContextConcern {
    doc /* Which participants set the space available to the following vehicle? */
    subject vehicle : VehicleSystem;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  view followingContextView {
    viewpoint selectedFollowingContext : OperationalContextDefinitionViewpoint {
      frame followingContextConcern;
    }
    expose followingContext;
    expose followingContext::*;
    attribute depth = 1;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }

  concern prematureMotionConcern : OperationalCapabilityConcern {
    doc /* How can road users and occupants avoid a collision if the lead car still blocks the path or stops again? */
    subject vehicle : VehicleSystem;
    stakeholder roadUser : RoadUser;
    stakeholder occupant : VehicleOccupant;
  }

  concern unnecessaryDelayConcern : OperationalCapabilityConcern {
    doc /* How can occupants continue their journey without an unnecessary wait once the path permits travel? */
    subject vehicle : VehicleSystem;
    stakeholder occupant : VehicleOccupant;
  }

  concern followingStoryConcern : OperationalStoryConcern {
    doc /* What can happen on the road when the application stops reporting the lead car? */
    subject vehicle : VehicleSystem;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  view followingStoryView {
    viewpoint selectedEncounter : OperationalStoryViewpoint {
      frame followingStoryConcern;
      frame prematureMotionConcern;
      frame unnecessaryDelayConcern;
    }
    expose followingStory;
    expose followingStory::*;
    expose LeadCarMotion;
    expose LeadCarMotion::*;
    expose journeyContext;
    expose DE4SDV_VehicleOperationalContext::driveInTraffic;
    expose coordinationQuestion;
    expose DE4SDV_VehicleSystem::vehicleCommandCoordinationGap;
    attribute depth = 1;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}
