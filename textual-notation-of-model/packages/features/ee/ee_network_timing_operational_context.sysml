/*
 * DE4SDV E/E vehicle-network timing: Phase 2 operational context.
 *
 * INC-EE-002, phase 2: what happens in the world of the timed zonal vehicle
 * network. The command source on the central computer gives the driving
 * command, the Eclipse S-CORE path hands it to the timed vehicle network,
 * external vehicle-domain applications offer competing non-safety background
 * traffic onto the network alongside the driving command, the timed vehicle
 * network carries the driving command on one of its two routes to the
 * actuation ECU while carrying competing background traffic to its
 * non-actuation destination, and the vehicle takes only the command that the
 * actuation ECU applies. The command source, the Eclipse S-CORE path, the
 * external background-traffic applications, the vehicle and the non-actuation
 * destination are System 1 parts outside the timed vehicle network, as phase
 * 0 draws the boundary. The software testbed, its host, traffic generators,
 * timestamp probes, clock-offset controls, command-stream replay, fault
 * injection, records and evaluators are System 2 and stay out of this
 * context. No hardware timing, safety, freedom-from-interference, compliance
 * or product-line admission claim is made.
 */

package DE4SDV_EENetworkTimingOperationalContext {
  private import DE4SDV_OperationalContext::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_SYSMODAdapter::*;
  private import DE4SDV_EENetworkTimingFraming::*;
  private import DE4SDV_EEArchitectureOperationalContext::DrivingCommandSource;
  private import DE4SDV_DriverAssistanceOperationalContext::DrivingCommand;
  private import DE4SDV_DriverAssistanceOperationalContext::SCORECommandAndWarningPath;
  private import SAF_Viewpoints::*;
  private import Views::*;

  /* ───────────────────── Phase 2: what happens in the world ───────────────────── */

  part def VehicleDomainBackgroundTrafficSource {
    doc /*
     * External vehicle-domain applications outside the timed vehicle network
     * offer competing non-safety background traffic onto the network
     * alongside the driving command. That traffic consists of bulk-burst and
     * steady non-actuation flows. This is a System 1 operational role with no
     * platform allocation. Concrete compute-node or domain platform
     * allocation belongs to phase 8. A Phase 8 allocation placing background
     * traffic inside the command path would reopen this boundary. In
     * verification a System 2 enabler stands in for it
     * (eeNetworkTimingVerificationEnvironment).
     */
  }

  part def NonActuationTrafficDestination {
    doc /*
     * External non-actuation consumer outside the timed vehicle network. It
     * receives only the competing non-safety background traffic carried away
     * from the actuation path and sends nothing back. This is a System 1
     * operational role with no platform allocation. Concrete sink allocation
     * belongs to phase 8. A Phase 8 allocation returning state into the
     * command loop would reopen this boundary.
     */
  }

  item def CompetingBackgroundTraffic {
    doc /*
     * Conceptual competing non-safety background traffic (bulk-burst and
     * steady non-actuation flows) offered by external vehicle-domain
     * applications across the timed vehicle network boundary alongside the
     * driving command. Kept untyped in phase 2: concrete traffic classes,
     * shaping disciplines and parameterization stay open for phases 5 to 8
     * (gapEETimingShapingMechanismOpen).
     */
  }

  part eeNetworkTimingOperationalContext : SystemContext {
    doc /*
     * The operational context of the timed zonal vehicle network. As phase 0
     * draws it, the system of interest stays a black box until the
     * architecture phases. Inside it sits the reused INC-EE-001 zonal vehicle
     * network. That network includes the central computer network side,
     * Ethernet backbone, two zone controllers, zone CAN FD buses, direct CAN
     * FD link and actuation ECU. Ethernet traffic shaping, priority queuing
     * and node clock synchronization extend that topology across the four
     * compute nodes.
     * Outside the system of interest sit System 1 roles only. Upstream roles
     * are the central-computer driving-command source, the Eclipse S-CORE
     * path, and external vehicle-domain applications offering competing
     * background traffic. Downstream are the subject vehicle, which receives
     * only the applied command or stop response, and the non-actuation
     * destination, which receives only carried background traffic. Neither
     * downstream role sends anything back. The central computer lies across
     * the boundary. System 2 enablers (testbed, host, traffic generators,
     * timestamp probes, clock-offset controls, replay, fault injection,
     * records and evaluators) stay in eeNetworkTimingVerificationEnvironment.
     * This is the operational environment, not a deployment decomposition.
     */
    part timedVehicleNetwork : EETimedVehicleNetworkSystem :>> systemOfInterest;
    part commandSource : DrivingCommandSource {
      doc /*
       * The source of the driving command on the central computer, building
       * on the INC-EE-001 baseline (asmEETimingBuildsOnINC001Baseline).
       */
    }
    part scorePath : SCORECommandAndWarningPath {
      doc /*
       * The Eclipse S-CORE path on the central computer. It hands the driving
       * command to the network side of the central computer and carries no
       * warning request in this increment.
       */
    }
    part backgroundTrafficSource : VehicleDomainBackgroundTrafficSource {
      doc /*
       * External vehicle-domain applications offering competing non-safety
       * background traffic onto the timed vehicle network alongside the
       * driving command.
       */
    }
    part vehicle : SubjectVehicle {
      doc /*
       * The vehicle whose steering, acceleration and brakes move it. It
       * receives only the driving command or stop response that the actuation
       * ECU applies and sends no sensor feedback back.
       */
    }
    part nonActuationDestination : NonActuationTrafficDestination {
      doc /*
       * The non-actuation destination that receives only the carried
       * competing background traffic separately from the actuation output to
       * the vehicle and sends nothing back.
       */
    }
  }

  /* Operational behavior: driving command and competing background traffic enter across the boundary; applied actuation command and carried background traffic leave separately; nothing flows back. */
  action def TimedVehicleNetworkOperation {
    doc /*
     * Concurrent operation in the world: the command source gives the driving
     * command, and the Eclipse S-CORE path hands it to the timed vehicle
     * network. Meanwhile, external vehicle-domain applications offer
     * competing non-safety background traffic. The timed vehicle network
     * carries the driving command on one of its two routes to actuation.
     * Concurrently, it carries competing background traffic to its
     * non-actuation destination separately from the actuation output. It
     * applies each timely valid command to the vehicle and applies no
     * untimely or invalid command. When no valid command reaches actuation in
     * time, it hands the stop response to the vehicle on the actuation
     * output. Neither the vehicle nor the non-actuation destination sends
     * anything back.
     */
    action giveDrivingCommand {
      doc /*
       * The command source: gives the driving command.
       */
      out drivingCommand : DrivingCommand;
    }

    action carryCommandOverSCORE {
      doc /*
       * The Eclipse S-CORE path: hands the driving command to the timed
       * vehicle network.
       */
      in drivingCommand : DrivingCommand;
      out carriedCommand : DrivingCommand;
    }

    flow from giveDrivingCommand.drivingCommand to carryCommandOverSCORE.drivingCommand;
    first giveDrivingCommand then carryCommandOverSCORE;

    action offerCompetingBackgroundTraffic {
      doc /*
       * External vehicle-domain applications: offer competing non-safety
       * background traffic onto the timed vehicle network alongside the
       * driving command.
       */
      out backgroundTraffic : CompetingBackgroundTraffic;
    }

    action carryTimedCommandUnderLoad {
      doc /*
       * The timed vehicle network carries the driving command on one of its
       * two routes alongside competing background traffic. It carries
       * competing background flows to their non-actuation destination
       * separately from the actuation output. It applies each timely valid
       * command to the vehicle and applies no untimely or invalid command.
       * Where no valid command reaches actuation in time, the stop response
       * leaves toward the vehicle on the same actuation flow.
       */
      in drivingCommand : DrivingCommand;
      in competingTraffic : CompetingBackgroundTraffic;
      out appliedCommand : DrivingCommand;
      out carriedBackgroundTraffic : CompetingBackgroundTraffic;
    }

    flow from carryCommandOverSCORE.carriedCommand to carryTimedCommandUnderLoad.drivingCommand;
    flow from offerCompetingBackgroundTraffic.backgroundTraffic to carryTimedCommandUnderLoad.competingTraffic;
    first carryCommandOverSCORE then carryTimedCommandUnderLoad;

    action moveVehicle {
      doc /*
       * The vehicle: receives only the applied driving command or stop
       * response; nothing flows back to the timed vehicle network.
       */
      in appliedCommand : DrivingCommand;
    }

    action receiveNonActuationTraffic {
      doc /*
       * The non-actuation destination: receives only the carried competing
       * background traffic; nothing flows back to the timed vehicle network.
       */
      in backgroundTraffic : CompetingBackgroundTraffic;
    }

    flow from carryTimedCommandUnderLoad.appliedCommand to moveVehicle.appliedCommand;
    flow from carryTimedCommandUnderLoad.carriedBackgroundTraffic to receiveNonActuationTraffic.backgroundTraffic;
  }

  action timedVehicleNetworkOperation : TimedVehicleNetworkOperation;

  /* Operational story on the SYSMOD seam. */
  use case def CarryTimedDrivingCommandUnderLoad :> SYSMODSystemUseCaseBase {
    doc /*
     * The timed zonal vehicle network in operation carries the driving
     * command to the actuation ECU on each of its two routes. Meanwhile,
     * competing non-safety background traffic shares the Ethernet backbone
     * and travels separately to its non-actuation destination. The network
     * accounts for node clock synchronization and clock offset. It applies no
     * untimely or invalid command. When no valid command reaches actuation in
     * time, it gives the vehicle the stop response.
     */
    attribute redefines ucMotivation = "The product line needs a timed zonal vehicle network whose Ethernet traffic shaping and node clock synchronization keep the driving command timely on both routes under competing background load while preserving INC-EE-001 command-detection and stop-response behavior.";
    attribute redefines ucTrigger = "The command source on the central computer gives driving commands through the Eclipse S-CORE path while external vehicle-domain applications offer competing non-safety background traffic onto the vehicle network.";
    attribute redefines ucResult = "Timely valid driving commands reach actuation and are applied to the vehicle on either route while competing background traffic reaches its non-actuation destination separately, untimely or invalid commands are not applied, and the vehicle receives the stop response when no valid command reaches actuation in time.";

    objective {
      doc /*
       * Frame the two routes under competing load, unshaped competing load on
       * the zone-controller route, node clock-offset effects, and fault or
       * untimely-command stop-response behavior. This framing selects no
       * shaping disciplines, clock-synchronization protocols or numeric
       * budgets. Criteria and explicit time-domain budgets belong to phase 5
       * and architecture to phases 6 to 8. No hardware timing, safety,
       * freedom-from-interference, compliance or product-line admission claim
       * is made.
       */
    }
  }

  use case timedVehicleNetworkStory : CarryTimedDrivingCommandUnderLoad {
    subject timedVehicleNetwork : EETimedVehicleNetworkSystem = eeNetworkTimingOperationalContext::timedVehicleNetwork;
    actor commandSource : DrivingCommandSource = eeNetworkTimingOperationalContext::commandSource;
    actor scorePath : SCORECommandAndWarningPath = eeNetworkTimingOperationalContext::scorePath;
    actor backgroundTrafficSource : VehicleDomainBackgroundTrafficSource = eeNetworkTimingOperationalContext::backgroundTrafficSource;
    actor vehicle : SubjectVehicle = eeNetworkTimingOperationalContext::vehicle;
    actor nonActuationDestination : NonActuationTrafficDestination = eeNetworkTimingOperationalContext::nonActuationDestination;

    objective {
      doc /*
       * Operate the timed zonal vehicle network under competing background
       * traffic and node clock-offset conditions without selecting shaping or
       * clock-synchronization mechanisms. No hardware timing, safety,
       * freedom-from-interference, compliance or product-line admission claim
       * is made.
       */
    }

    first start;
    then include carryCommandOnZoneRouteUnderShapedLoad;
    then include carryCommandOnDirectLinkUnderBackboneLoad;
    then include carryCommandUnderUnshapedCompetingLoad;
    then include carryCommandUnderNodeClockOffset;
    then include respondToFaultOrUntimelyCommandUnderLoad;
    then done;
  }

  use case carryCommandOnZoneRouteUnderShapedLoad {
    subject timedVehicleNetwork : EETimedVehicleNetworkSystem = eeNetworkTimingOperationalContext::timedVehicleNetwork;
    actor commandSource : DrivingCommandSource = eeNetworkTimingOperationalContext::commandSource;
    actor scorePath : SCORECommandAndWarningPath = eeNetworkTimingOperationalContext::scorePath;
    actor backgroundTrafficSource : VehicleDomainBackgroundTrafficSource = eeNetworkTimingOperationalContext::backgroundTrafficSource;
    actor vehicle : SubjectVehicle = eeNetworkTimingOperationalContext::vehicle;
    actor nonActuationDestination : NonActuationTrafficDestination = eeNetworkTimingOperationalContext::nonActuationDestination;

    objective {
      doc /*
       * SC-EE-008 (zone-controller route under shaped competing load): the
       * driving command enters the timed vehicle network from the Eclipse
       * S-CORE path. It crosses the Ethernet backbone and a zone controller
       * alongside competing background traffic with traffic shaping active.
       * The actuation ECU receives the timely valid command and applies it to
       * the vehicle. Meanwhile, competing background traffic leaves toward
       * its non-actuation destination separately from the actuation output.
       * Shaping discipline and concrete budgets wait for phases 5 to 8. No
       * hardware timing, safety, freedom-from-interference, compliance or
       * product-line admission claim is made.
       */
    }

    first start;
    then done;
  }

  use case carryCommandOnDirectLinkUnderBackboneLoad {
    subject timedVehicleNetwork : EETimedVehicleNetworkSystem = eeNetworkTimingOperationalContext::timedVehicleNetwork;
    actor commandSource : DrivingCommandSource = eeNetworkTimingOperationalContext::commandSource;
    actor scorePath : SCORECommandAndWarningPath = eeNetworkTimingOperationalContext::scorePath;
    actor backgroundTrafficSource : VehicleDomainBackgroundTrafficSource = eeNetworkTimingOperationalContext::backgroundTrafficSource;
    actor vehicle : SubjectVehicle = eeNetworkTimingOperationalContext::vehicle;
    actor nonActuationDestination : NonActuationTrafficDestination = eeNetworkTimingOperationalContext::nonActuationDestination;

    objective {
      doc /*
       * SC-EE-009 (direct link under concurrent backbone load): the driving
       * command enters the timed vehicle network from the Eclipse S-CORE
       * path. It takes the direct link that bypasses the Ethernet backbone
       * and zone controllers while competing background traffic loads the
       * backbone and non-actuation zone. The actuation ECU receives the
       * timely valid command and applies it to the vehicle. Meanwhile,
       * competing background traffic leaves toward its non-actuation
       * destination. Concrete budgets wait for phase 5. No hardware timing,
       * safety, freedom-from-interference, compliance or product-line
       * admission claim is made.
       */
    }

    first start;
    then done;
  }

  use case carryCommandUnderUnshapedCompetingLoad {
    subject timedVehicleNetwork : EETimedVehicleNetworkSystem = eeNetworkTimingOperationalContext::timedVehicleNetwork;
    actor commandSource : DrivingCommandSource = eeNetworkTimingOperationalContext::commandSource;
    actor scorePath : SCORECommandAndWarningPath = eeNetworkTimingOperationalContext::scorePath;
    actor backgroundTrafficSource : VehicleDomainBackgroundTrafficSource = eeNetworkTimingOperationalContext::backgroundTrafficSource;
    actor vehicle : SubjectVehicle = eeNetworkTimingOperationalContext::vehicle;
    actor nonActuationDestination : NonActuationTrafficDestination = eeNetworkTimingOperationalContext::nonActuationDestination;

    objective {
      doc /*
       * SC-EE-010 (zone-controller route under unshaped competing load): the
       * driving command enters the timed vehicle network from the Eclipse
       * S-CORE path. It traverses the Ethernet backbone and a zone controller
       * without backbone traffic shaping active while competing background
       * traffic shares the backbone. That competing background traffic leaves
       * toward its non-actuation destination. The actuation ECU applies
       * timely valid commands to the vehicle and applies no untimely command.
       * When no valid command reaches actuation in time, it gives the vehicle
       * the stop response. Concrete budgets wait for phase 5. No hardware
       * timing, safety, freedom-from-interference, compliance or product-line
       * admission claim is made.
       */
    }

    first start;
    then done;
  }

  use case carryCommandUnderNodeClockOffset {
    subject timedVehicleNetwork : EETimedVehicleNetworkSystem = eeNetworkTimingOperationalContext::timedVehicleNetwork;
    actor commandSource : DrivingCommandSource = eeNetworkTimingOperationalContext::commandSource;
    actor scorePath : SCORECommandAndWarningPath = eeNetworkTimingOperationalContext::scorePath;
    actor backgroundTrafficSource : VehicleDomainBackgroundTrafficSource = eeNetworkTimingOperationalContext::backgroundTrafficSource;
    actor vehicle : SubjectVehicle = eeNetworkTimingOperationalContext::vehicle;
    actor nonActuationDestination : NonActuationTrafficDestination = eeNetworkTimingOperationalContext::nonActuationDestination;

    objective {
      doc /*
       * SC-EE-011 (node clock synchronization, clock offset and drift): this
       * scenario covers either route. The timed vehicle network operates
       * under node clock synchronization, clock offset or drift across the
       * compute nodes alongside competing background traffic. Within bounded
       * clock-offset tolerance the actuation ECU accepts and applies valid
       * timely commands; beyond tolerance an untimely command is not applied.
       * Clock-synchronization mechanism and concrete offset limits wait for
       * phases 5 to 8. No hardware timing, safety, freedom-from-interference,
       * compliance or product-line admission claim is made.
       */
    }

    first start;
    then done;
  }

  use case respondToFaultOrUntimelyCommandUnderLoad {
    subject timedVehicleNetwork : EETimedVehicleNetworkSystem = eeNetworkTimingOperationalContext::timedVehicleNetwork;
    actor commandSource : DrivingCommandSource = eeNetworkTimingOperationalContext::commandSource;
    actor scorePath : SCORECommandAndWarningPath = eeNetworkTimingOperationalContext::scorePath;
    actor backgroundTrafficSource : VehicleDomainBackgroundTrafficSource = eeNetworkTimingOperationalContext::backgroundTrafficSource;
    actor vehicle : SubjectVehicle = eeNetworkTimingOperationalContext::vehicle;
    actor nonActuationDestination : NonActuationTrafficDestination = eeNetworkTimingOperationalContext::nonActuationDestination;

    objective {
      doc /*
       * SC-EE-012 (fault, untimely command or link loss under load): this
       * scenario preserves the command-detection and stop-response properties
       * of INC-EE-001. The timed vehicle network encounters a command fault,
       * untimely command or link loss under competing background traffic on
       * either route. The actuation ECU detects and rejects any invalid or
       * untimely command so it is not applied. When no valid command reaches
       * actuation in time, the vehicle receives the stop response. Exact
       * limits wait for phase 5. No hardware timing, safety,
       * freedom-from-interference, compliance or product-line admission claim
       * is made.
       */
    }

    first start;
    then done;
  }

  /* Traces to the Phase 0 records this context implements. */
  dependency timedNetworkStoryAnswersProblem
    from timedVehicleNetworkStory
    to DE4SDV_EENetworkTimingFraming::eeNetworkTimingProblem;
  dependency timedCommandSourceOnINC001Baseline
    from eeNetworkTimingOperationalContext::commandSource
    to DE4SDV_EENetworkTimingFraming::asmEETimingBuildsOnINC001Baseline;
  dependency timedScorePathOnINC001Baseline
    from eeNetworkTimingOperationalContext::scorePath
    to DE4SDV_EENetworkTimingFraming::asmEETimingBuildsOnINC001Baseline;
  dependency backgroundSourceOnShapingGap
    from VehicleDomainBackgroundTrafficSource
    to DE4SDV_EENetworkTimingFraming::gapEETimingShapingMechanismOpen;
  dependency nonActuationDestinationOnShapingGap
    from NonActuationTrafficDestination
    to DE4SDV_EENetworkTimingFraming::gapEETimingShapingMechanismOpen;
  dependency competingTrafficItemOnShapingGap
    from CompetingBackgroundTraffic
    to DE4SDV_EENetworkTimingFraming::gapEETimingShapingMechanismOpen;
  dependency timedStoryOnBudgetsGap
    from timedVehicleNetworkStory
    to DE4SDV_EENetworkTimingFraming::gapEETimingBudgetsNotSet;
  dependency timedStoryOnClockSyncGap
    from timedVehicleNetworkStory
    to DE4SDV_EENetworkTimingFraming::gapEETimingClockSyncModelOpen;

  comment timedBoundaryNoFeedbackComment about DE4SDV_EENetworkTimingFraming::eeTimingSensorFeedbackOutOfScope
  /*
   * Phase 2 draws no upstream flow from the subject vehicle or the
   * non-actuation destination back into the timed vehicle network. Adding
   * sensor feedback or closed-loop driving from the vehicle would reopen
   * this operational context.
   */

  comment timedBackgroundPlatformComment about DE4SDV_EENetworkTimingFraming::gapEETimingShapingMechanismOpen
  /*
   * VehicleDomainBackgroundTrafficSource and NonActuationTrafficDestination
   * are System 1 operational roles with no concrete platform allocation.
   * Phases 6 to 8 decide concrete shaping disciplines, competing traffic
   * classes and physical platform allocation.
   */

  concern eeNetworkTimingContextConcern : OperationalContextConcern {
    doc /*
     * System architects, systems engineers and open-source reviewers need to
     * see what sits inside the timed zonal vehicle network and what sits
     * around it. Around it sit the driving-command source, the Eclipse S-CORE
     * path and the external vehicle-domain applications offering competing
     * background traffic. Also around it sit the subject vehicle and the
     * non-actuation destination. They need to see which item crosses the
     * boundary in which direction, with no upstream feedback.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view eeNetworkTimingOperationalContextView {
    viewpoint eeNetworkTimingContextViewpoint : OperationalContextDefinitionViewpoint {
      frame eeNetworkTimingContextConcern;
    }

    expose eeNetworkTimingOperationalContext;
    expose eeNetworkTimingOperationalContext::*;
    expose timedVehicleNetworkOperation;
    attribute depth = 2;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }

  concern eeNetworkTimingStoryConcern : OperationalStoryConcern {
    doc /*
     * Systems engineers, verification engineers and open-source reviewers
     * need the timed zonal vehicle network told in stakeholder language. The
     * story covers driving-command carriage on the zone-controller route
     * under shaped competing load and on the direct link under concurrent
     * backbone load. It also covers unshaped competing load, node clock
     * offset or drift, and faults or untimely commands leading to the stop
     * response.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view eeNetworkTimingOperationalStoryView {
    viewpoint eeNetworkTimingStoryViewpoint : OperationalStoryViewpoint {
      frame eeNetworkTimingStoryConcern;
      frame eeTimedVehicleCommandConcern;
    }

    expose timedVehicleNetworkStory;
    expose timedVehicleNetworkStory::*;
    attribute depth = 1;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}
