package DE4SDV_AEBSVehicleTargetOperationalContext {
  private import DE4SDV_AEBSOperationalContext::AEBSSubjectVehicle;
  private import DE4SDV_AEBSOperationalContext::aebsOperationalContext;
  private import DE4SDV_OperationalContext::Driver;
  private import DE4SDV_OperationalContext::VehicleTarget;
  private import DE4SDV_OperationalContext::RoadEnvironment;
  private import DE4SDV_OperationalContext::Scenario;
  private import DE4SDV_Stakeholders::RoadUser;
  private import DE4SDV_Stakeholders::VehicleOccupant;
  private import DE4SDV_SYSMODAdapter::SYSMODSystemUseCaseBase;
  private import SAF_Viewpoints::OperationalStoryConcern;
  private import SAF_Viewpoints::OperationalStoryViewpoint;
  private import ScalarValues::Boolean;
  private import Views::asTreeDiagram;

  concern missedIntervention : OperationalStoryConcern {
    doc /* If the driving application does too little, can the vehicle still
         * warn the driver and brake in time? Consider both the occupants
         * and the people in the car ahead. */
    subject vehicle : AEBSSubjectVehicle;
    stakeholder driver : RoadUser;
    stakeholder occupant : VehicleOccupant;
    stakeholder otherRoadUser : RoadUser;
  }

  concern unnecessaryIntervention : OperationalStoryConcern {
    doc /* Can the vehicle avoid a false collision warning and sudden braking
         * that could startle the driver, injure an occupant or put following
         * traffic at risk? */
    subject vehicle : AEBSSubjectVehicle;
    stakeholder driver : RoadUser;
    stakeholder occupant : VehicleOccupant;
    stakeholder otherRoadUser : RoadUser;
  }

  use case def ApproachVehicleTarget :> SYSMODSystemUseCaseBase {
    subject subjectVehicle : AEBSSubjectVehicle;
    actor driver : Driver;
    actor vehicleTarget : VehicleTarget;
    actor roadEnvironment : RoadEnvironment;
    attribute redefines ucMotivation = "The driver needs protection against a collision without needless warnings or emergency stops.";
    attribute redefines ucTrigger = "The vehicle approaches a car ahead or beside its path.";
    attribute redefines ucResult = "The vehicle warns the driver when needed and brakes if the remaining risk warrants it and the driver does not override.";
    objective {
      doc /* Avoid or mitigate a collision without treating every approach as an emergency. */
    }
  }

  use case approachVehicleTarget : ApproachVehicleTarget {
    doc /* In this draft story, the common AEBS monitors risk continuously
         * while enabled. It does not wait for a driving application to
         * select a target, report a fault or finish its next cycle.
         * Consider what the vehicle can observe at each decision, not what
         * happens later. A missed report alone neither demands braking nor
         * proves that the path is clear. Ending an emergency request does
         * not authorize acceleration.
         * The examples assume AEBS is enabled and no decisive override occurs.
         * If observations cannot distinguish the alternatives in time,
         * the response to degraded inputs remains an open question. */
    subject subjectVehicle = aebsOperationalContext::subjectVehicle;
    actor driver = aebsOperationalContext::driver;
    actor vehicleTarget = aebsOperationalContext::vehicleTarget;
    actor roadEnvironment = aebsOperationalContext::roadEnvironment;
  }

  // The existing same-lane story describes mitigation, not every approach.
  dependency mitigationReference from approachVehicleTarget
    to DE4SDV_AEBSOperationalContext::vehicleTargetForwardCollisionStory;

  occurrence def VehicleTargetEncounter :> Scenario {
    doc /* Draft expectations over one approach, not measured outcomes or
         * activation rules. A warning means the driver receives a collision
         * warning. Emergency braking means the vehicle brakes in response
         * to an AEBS emergency request. Ordinary braking by the driver or
         * the driving application does not count. A request alone establishes
         * neither result. */
    attribute driverWarningExpected : Boolean;
    attribute emergencyBrakingExpected : Boolean;
  }

  occurrence stationaryCarInPath : VehicleTargetEncounter {
    doc /* The car stands in the lane. The gap keeps closing. Ordinary slowing
         * cannot prevent an imminent collision. There is time to warn. */
    attribute :>> driverWarningExpected = true;
    attribute :>> emergencyBrakingExpected = true;
  }
  occurrence stationaryCarBesidePath : VehicleTargetEncounter {
    doc /* At the same approach speed and forward distance, the whole car
         * stays beside the path. There is no other threat. */
    attribute :>> driverWarningExpected = false;
    attribute :>> emergencyBrakingExpected = false;
  }
  occurrence slowerCarWithConflict : VehicleTargetEncounter {
    doc /* The car ahead travels more slowly. The driver has time to respond
         * to a warning, but the gap still closes too fast to avoid impact
         * with ordinary braking. */
    attribute :>> driverWarningExpected = true;
    attribute :>> emergencyBrakingExpected = true;
  }
  occurrence driverSlowsAfterWarning : VehicleTargetEncounter {
    doc /* On the same approach, the driver responds to the warning in time.
         * Braking restores a safe gap before emergency braking is needed. */
    attribute :>> driverWarningExpected = true;
    attribute :>> emergencyBrakingExpected = false;
  }
  occurrence slowerCarWithoutConflict : VehicleTargetEncounter {
    doc /* Early slowing matches the speed of the car ahead at a safe gap
         * before a collision warning is needed. */
    attribute :>> driverWarningExpected = false;
    attribute :>> emergencyBrakingExpected = false;
  }
  // The reference driving candidate excludes the tight bend with guard
  // pipes and the turn at a corner. The blocked turn is a contrast, not guidance.
  occurrence stationaryCarBeyondBend : VehicleTargetEncounter {
    doc /* A car stands straight ahead just outside the guard pipes on the
         * outer edge of a tight bend. The vehicle follows the bend and
         * passes clear of both the pipes and the car. */
    attribute :>> driverWarningExpected = false;
    attribute :>> emergencyBrakingExpected = false;
  }
  occurrence turningCarClearsPath : VehicleTargetEncounter {
    doc /* The lead car slows and turns off at a corner. The vehicle continues
         * straight. The car clears the path with room to spare. No threat develops. */
    attribute :>> driverWarningExpected = false;
    attribute :>> emergencyBrakingExpected = false;
  }
  occurrence turningCarBlocksPath : VehicleTargetEncounter {
    doc /* The same turn at the corner starts, but the car stops partly across the path.
         * There is time to warn. Without emergency braking the vehicle
         * will strike the car. */
    attribute :>> driverWarningExpected = true;
    attribute :>> emergencyBrakingExpected = true;
  }

  dependency roadAlternatives from approachVehicleTarget
    to stationaryCarInPath, stationaryCarBesidePath, slowerCarWithConflict,
       driverSlowsAfterWarning, slowerCarWithoutConflict, stationaryCarBeyondBend,
       turningCarClearsPath, turningCarBlocksPath;

  // Each challenge depends on both road examples for comparison. The links
  // do not prescribe a sequence or supply information to the vehicle.
  occurrence missedTarget : Scenario {
    doc /* The application keeps sending commands but never reports the car.
         * What distinguishes a blocked lane from a car parked beside it? */
  }
  dependency missedTargetContrast from missedTarget
    to stationaryCarInPath, stationaryCarBesidePath;

  occurrence weakBraking : Scenario {
    doc /* The application asks for too little braking. Can the vehicle still
         * warn and brake in time for the stationary car? For the slower car,
         * compare the risk with and without effective driver braking after
         * the warning. */
  }
  dependency stationaryUnderbraking from weakBraking to stationaryCarInPath;
  dependency weakBrakingContrast from weakBraking
    to slowerCarWithConflict, driverSlowsAfterWarning;

  occurrence missingCycle : Scenario {
    doc /* The application stops responding during the approach. No new
         * command arrives. Can the vehicle warn and brake in time without
         * another cycle? Consider the bend separately as a check against
         * needless intervention, not as a matched straight approach. */
  }
  dependency missingCycleContrast from missingCycle
    to stationaryCarInPath, stationaryCarBeyondBend;

  occurrence lostTargetReport : Scenario {
    doc /* The application reports the lead car, then stops reporting it
         * as the vehicle slows. Keep that report history the same. Compare
         * a completed turn with a car that moves and stops in the path.
         * What observations distinguish them before the vehicle must act? */
  }
  dependency lostReportContrast from lostTargetReport
    to turningCarBlocksPath, turningCarClearsPath;

  view aebsVehicleTargetEncounterView {
    viewpoint encounterStory : OperationalStoryViewpoint {
      frame missedIntervention;
      frame unnecessaryIntervention;
    }
    expose DE4SDV_AEBSVehicleTargetOperationalContext::approachVehicleTarget;
    expose DE4SDV_AEBSVehicleTargetOperationalContext::stationaryCarInPath;
    expose DE4SDV_AEBSVehicleTargetOperationalContext::stationaryCarBesidePath;
    expose DE4SDV_AEBSVehicleTargetOperationalContext::slowerCarWithConflict;
    expose DE4SDV_AEBSVehicleTargetOperationalContext::driverSlowsAfterWarning;
    expose DE4SDV_AEBSVehicleTargetOperationalContext::slowerCarWithoutConflict;
    expose DE4SDV_AEBSVehicleTargetOperationalContext::stationaryCarBeyondBend;
    expose DE4SDV_AEBSVehicleTargetOperationalContext::turningCarClearsPath;
    expose DE4SDV_AEBSVehicleTargetOperationalContext::turningCarBlocksPath;
    expose DE4SDV_AEBSVehicleTargetOperationalContext::missedTarget;
    expose DE4SDV_AEBSVehicleTargetOperationalContext::weakBraking;
    expose DE4SDV_AEBSVehicleTargetOperationalContext::missingCycle;
    expose DE4SDV_AEBSVehicleTargetOperationalContext::lostTargetReport;
    attribute depth = 1;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}
