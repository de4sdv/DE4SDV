/*
 * DE4SDV E/E vehicle-network timing functional architecture.
 *
 * INC-EE-002, phase 6: the functions of the timed vehicle network and the
 * requirements of phase 5 each carries. Seven functions record timed network
 * identity, synchronize compute-node clocks, take driving commands, and carry
 * driving commands under competing load. They also carry competing background
 * traffic, check driving commands against the local node clock, and apply
 * valid commands or give the stop response. Eleven requirements are allocated
 * to those seven functions. Two structural constraints stay unallocated here:
 * REQ-EE-011 holds both routes, traffic-shaping elements and
 * clock-synchronization elements in one topology. REQ-EE-013 confines driving
 * commands to the active route and competing background traffic to its
 * separate path. Phase 7 defines the logical elements for those constraints,
 * and phase 8 places the realizing elements and carries them by dependency. An
 * allocation assigns responsibility only (allocatedTo); it asserts no
 * satisfaction. Node-boundary terms such as actuation ECU and central computer
 * network node come from phase 5. No logical element, element of a route,
 * transport or technology is chosen, and no safety or
 * freedom-from-interference claim is made.
 *
 * The functions do not depend on the route: each run takes one active route.
 * Phase 7 allocates functions to logical elements, including logical shaping,
 * clock-synchronization and separate path elements. Phase 8 chooses the
 * concrete traffic-shaping discipline, background traffic classes,
 * clock-synchronization mechanism, physical media, configuration files and
 * signal typing. The stop response is a state of applyTimedDrivingCommand at
 * the actuation ECU, on the same output as applied commands.
 * checkTimedDrivingCommand stands apart because command validity reads the
 * synchronized local node clock while applyTimedDrivingCommand tracks absence
 * on monotonic local time. No flow connects carryCompetingBackgroundTraffic to
 * command checking or actuation output.
 *
 * The timed vehicle network in operation is a process, not a second
 * architecture. The command source gives each driving command, and the Eclipse
 * S-CORE path hands it to the timed vehicle network. External vehicle-domain
 * applications offer competing non-safety background traffic at the
 * competing-load boundary interface. The vehicle moves by what the actuation
 * ECU gives it, and the non-actuation destination receives only carried
 * background traffic. Those are context-element functions outside the timed
 * vehicle network scope. EETimedVehicleNetworkSystemProcess runs the network
 * as one action between those phase 2 context parts, bound by reference.
 * applyTimedDrivingCommand depends on EETimedActuationStates, and
 * EETimedVehicleNetworkFunctionalBoundary defines the four conceptual boundary
 * ports. No vehicle signal specification is imported or used anywhere in this
 * package. Interface quantities use ISQ values or natural counts, and signal
 * typing starts in phase 8.
 *
 * Following the INC-EE-001 startup identity readback pattern,
 * recordTimedNetworkIdentity takes four startup identity reports
 * (EETimedElementIdentityReport) before taking the first driving command.
 * Reports come from carryTimedDrivingCommand, carryCompetingBackgroundTraffic,
 * synchronizeNodeClocks and checkTimedDrivingCommand across intake, carriage,
 * clock synchronization and actuation. Phase 7 may split intake or application
 * reports if it assigns them to separate logical elements. The timed network
 * identity record binds active route, topology, commit, source diff,
 * configuration file digests and every external runtime setting verbatim.
 */

package DE4SDV_EENetworkTimingFunctionalArchitecture {
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_TraceVocabulary::AllocatableFunction;
  private import DE4SDV_EENetworkTimingFraming::EETimedVehicleNetworkSystem;
  private import DE4SDV_EENetworkTimingFraming::eeCompetingLoadExchangeConcern;
  private import DE4SDV_EENetworkTimingFraming::eeTimingClockBehaviorConcern;
  private import DE4SDV_EENetworkTimingOperationalContext::CompetingBackgroundTraffic;
  private import DE4SDV_EENetworkTimingOperationalContext::NonActuationTrafficDestination;
  private import DE4SDV_EENetworkTimingOperationalContext::VehicleDomainBackgroundTrafficSource;
  private import DE4SDV_EENetworkTimingOperationalContext::eeNetworkTimingOperationalContext;
  private import DE4SDV_EEArchitectureOperationalContext::DrivingCommandSource;
  private import DE4SDV_DriverAssistanceOperationalContext::DrivingCommand;
  private import DE4SDV_DriverAssistanceOperationalContext::SCORECommandAndWarningPath;
  private import DE4SDV_OperationalContext::SubjectVehicle;
  private import DE4SDV_DriverAssistanceFunctionalArchitecture::DrivingCommandOutput;
  private import DE4SDV_EENetworkTimingNeedsRequirements::*;
  private import ScalarValues::Natural;
  private import SAF_Viewpoints::*;
  private import StandardViewDefinitions::*;
  private import SysideViews::**;
  private import Views::*;

  /* The items the functions exchange inside the timed vehicle network */

  item def EETimedNetworkIdentityRecord {
    doc /*
     * The timed network identity record of one run, by the phase 5 term timed
     * network identity. Recorded before the timed vehicle network takes the
     * first driving command of the run.
     */
  }

  item def EETimedElementIdentityReport {
    doc /*
     * Startup identity report of an internal function group, sent to
     * recordTimedNetworkIdentity before taking the first driving command.
     * Carries topology, active route, commit, source diff, configuration file
     * digests and external runtime settings verbatim; it is no vehicle signal.
     */
  }

  item def EETimedLocalClockReading {
    doc /*
     * Local node clock reading on the simulation-time epoch provided by
     * synchronizeNodeClocks to checkTimedDrivingCommand for command-age
     * validity evaluation. Carries a conceptual ISQ duration value and is no
     * vehicle signal or protocol timestamp.
     */
    attribute localTime : ISQ::DurationValue;
  }

  /* The functions of the context elements of phase 2 */

  action def EETimedContextFunction {
    doc /*
     * A behavior of a phase 2 context element while the timed vehicle network
     * operates. It lies outside the timed vehicle network scope: the network
     * does not provide it and no phase 5 requirement allocates to it.
     */
  }

  action def EETimedGiveDrivingCommand :> EETimedContextFunction {
    doc /*
     * The command source: gives each driving command at 100 ms of simulation
     * time cadence with its steering angle, acceleration and detection parts.
     */
    out drivingCommand : DrivingCommand;
  }

  action def EETimedCarryCommandOverSCORE :> EETimedContextFunction {
    doc /*
     * The Eclipse S-CORE path: hands each driving command to the timed vehicle
     * network at the command boundary interface, with no exchange beside it.
     */
    in drivingCommand : DrivingCommand;
    out carriedCommand : DrivingCommand;
  }

  action def EETimedOfferCompetingBackgroundTraffic :> EETimedContextFunction {
    doc /*
     * External vehicle-domain applications: offer competing non-safety
     * background traffic onto the timed vehicle network at the competing-load
     * boundary interface alongside driving commands.
     */
    out backgroundTraffic : CompetingBackgroundTraffic;
  }

  action def EETimedMoveVehicle :> EETimedContextFunction {
    doc /*
     * The subject vehicle: steering, acceleration and brakes move it by what
     * the actuation ECU gives it. Nothing flows back to the timed vehicle
     * network.
     */
    in appliedCommand : DrivingCommand;
  }

  action def EETimedReceiveNonActuationTraffic :> EETimedContextFunction {
    doc /*
     * The non-actuation destination: receives only the carried competing
     * non-safety background traffic at the non-actuation boundary interface.
     * Nothing flows back to the timed vehicle network.
     */
    in backgroundTraffic : CompetingBackgroundTraffic;
  }

  /* Functions */

  action def EETimedRecordNetworkIdentity :> AllocatableFunction {
    doc /*
     * Records the timed network identity of each run before taking the first
     * driving command. Takes startup identity reports from
     * carryTimedDrivingCommand, carryCompetingBackgroundTraffic,
     * synchronizeNodeClocks and checkTimedDrivingCommand across intake,
     * carriage, clock synchronization and actuation. Does so before the first
     * command so that each verdict binds active route, topology, commit,
     * source diff and configuration file digests. Also records every runtime
     * setting read from outside a file verbatim, including traffic-shaping and
     * clock configuration.
     */
    in commandCarrierIdentityReport : EETimedElementIdentityReport;
    in backgroundCarrierIdentityReport : EETimedElementIdentityReport;
    in clockSyncIdentityReport : EETimedElementIdentityReport;
    in checkIdentityReport : EETimedElementIdentityReport;
    out identityRecord : EETimedNetworkIdentityRecord;
  }

  action def EETimedSynchronizeNodeClocks :> AllocatableFunction {
    doc /*
     * Synchronizes local node clocks across the four compute nodes relative to
     * the central computer network node's local node clock. Outside unshaped
     * control runs (SC-EE-010), holds absolute clock offset within 5 ms of
     * wall-clock time. That bound applies in runs without link loss, a 300 ms
     * delay fault or clock-offset injection. Exposes the actuation node's
     * current local node clock reading to checkTimedDrivingCommand, including
     * under SC-EE-011 clock-offset injection. Sends its startup identity
     * report to recordTimedNetworkIdentity before the first command. Logical
     * element allocation stays open for phase 7. Concrete
     * clock-synchronization mechanism stays open for phase 8.
     */
    out localClockReading : EETimedLocalClockReading;
    out clockSyncIdentityReport : EETimedElementIdentityReport;
  }

  action def EETimedTakeDrivingCommand :> AllocatableFunction {
    doc /*
     * Takes each driving command at the command boundary interface as the
     * Eclipse S-CORE path gives it there, at its simulation time and
     * wall-clock time. Takes driving commands from nowhere else. Hands each
     * taken command straight to carryTimedDrivingCommand.
     */
    in drivingCommand : DrivingCommand;
    out takenCommand : DrivingCommand;
  }

  action def EETimedCarryDrivingCommand :> AllocatableFunction {
    doc /*
     * Outside unshaped control runs (SC-EE-010), carries each driving command
     * unaffected by a fault once, in order and with all five parts unchanged.
     * Passes on the issue time, sequence count and check value as received
     * without computing any detection part anew. Outside unshaped control runs
     * (SC-EE-010) and 300 ms delay-fault runs (SC-EE-012), shares the 20 ms
     * wall-clock carriage-delay ceiling including arrival check and output
     * commit. In fault-free runs outside unshaped control runs (SC-EE-010),
     * shares the 5 ms wall-clock 99th-minus-50th-percentile carriage-delay
     * spread. Sends its startup identity report to recordTimedNetworkIdentity
     * before the first command; concrete shaping discipline stays open for
     * phase 8.
     */
    in takenCommand : DrivingCommand;
    out carriedCommand : DrivingCommand;
    out commandCarrierIdentityReport : EETimedElementIdentityReport;
  }

  action def EETimedCarryCompetingBackgroundTraffic :> AllocatableFunction {
    doc /*
     * Carries at least 80% of offered competing non-safety background traffic
     * bytes from the competing-load boundary to the non-actuation boundary
     * without path link loss. Has no flow to command checking or actuation
     * output. Sends its startup identity report to recordTimedNetworkIdentity
     * before the first driving command.
     */
    in competingTraffic : CompetingBackgroundTraffic;
    out carriedBackgroundTraffic : CompetingBackgroundTraffic;
    out backgroundCarrierIdentityReport : EETimedElementIdentityReport;
  }

  action def EETimedCheckDrivingCommand :> AllocatableFunction {
    doc /*
     * Decides by the phase 5 term valid driving command whether each driving
     * command reaching the actuation ECU is valid. Checks the check value and
     * checks sequence count one more than reference count. Checks issue time
     * against the local node clock reading across [-5 ms, +100 ms] of
     * simulation time. Shares the 20 ms wall-clock carriage-delay ceiling
     * outside SC-EE-010 and 300 ms delay-fault runs because carriage delay
     * includes arrival check. Shares the 5 ms wall-clock delay-spread bound in
     * fault-free runs outside SC-EE-010. Passes each valid command to
     * applyTimedDrivingCommand, passes nothing for invalid commands, and sends
     * its startup identity report to recordTimedNetworkIdentity.
     */
    in carriedCommand : DrivingCommand;
    in localClockReading : EETimedLocalClockReading;
    out validCommand : DrivingCommand;
    out checkIdentityReport : EETimedElementIdentityReport;
  }

  action def EETimedApplyDrivingCommand :> AllocatableFunction {
    doc /*
     * Applies each valid driving command at the actuation ECU upon arrival
     * check without queued delay within its carriage delay. Shares the 20 ms
     * wall-clock carriage-delay ceiling and 5 ms wall-clock spread because
     * carriage delay includes output commit when applied. Holds the steering
     * angle and acceleration of the last valid command applied, and gives
     * nothing before the first, until the stop response starts. Tracks absence
     * on elapsed local time independent of synchronized clock-offset steps.
     * Once more than 200 ms of simulation time pass with no valid command
     * reaching actuation, applies no later command. Starts the stop response
     * later than 200 ms and at most 300 ms of simulation time after last valid
     * arrival or run start. That response holds until run end with 4 m/s²
     * deceleration, within REQ-DRIVING-020 tolerance, and last valid steering
     * angle or 0°.
     */
    in validCommand : DrivingCommand;
    out appliedCommand : DrivingCommand;
  }

  /* The functional breakdown of the timed vehicle network */

  action def EETimedVehicleNetworkFunctionalFlow {
    doc /*
     * The timed vehicle network broken into seven functions and their internal
     * items. Driving commands enter from the Eclipse S-CORE path and leave as
     * applied actuation commands or the stop response. Competing background
     * traffic enters at the competing-load boundary and leaves at the
     * non-actuation boundary with no flow into command checking or actuation.
     * synchronizeNodeClocks feeds local clock readings only to
     * checkTimedDrivingCommand, leaving applyTimedDrivingCommand on monotonic
     * elapsed absence. recordTimedNetworkIdentity runs before taking the first
     * driving command using startup identity reports from carriage, background
     * carriage, clock synchronization and checking.
     */
    in item drivingCommand : DrivingCommand;
    in item competingTraffic : CompetingBackgroundTraffic;
    out item appliedCommand : DrivingCommand;
    out item carriedBackgroundTraffic : CompetingBackgroundTraffic;

    action recordTimedNetworkIdentity : EETimedRecordNetworkIdentity {
      in commandCarrierIdentityReport;
      in backgroundCarrierIdentityReport;
      in clockSyncIdentityReport;
      in checkIdentityReport;
      out identityRecord;
    }

    action synchronizeNodeClocks : EETimedSynchronizeNodeClocks {
      out localClockReading;
      out clockSyncIdentityReport;
    }

    action takeTimedDrivingCommand : EETimedTakeDrivingCommand {
      in drivingCommand = EETimedVehicleNetworkFunctionalFlow::drivingCommand;
      out takenCommand;
    }
    first recordTimedNetworkIdentity then takeTimedDrivingCommand;

    action carryTimedDrivingCommand : EETimedCarryDrivingCommand {
      in takenCommand;
      out carriedCommand;
      out commandCarrierIdentityReport;
    }
    flow from takeTimedDrivingCommand.takenCommand to carryTimedDrivingCommand.takenCommand;
    flow from carryTimedDrivingCommand.commandCarrierIdentityReport to recordTimedNetworkIdentity.commandCarrierIdentityReport;

    action carryCompetingBackgroundTraffic : EETimedCarryCompetingBackgroundTraffic {
      in competingTraffic = EETimedVehicleNetworkFunctionalFlow::competingTraffic;
      out carriedBackgroundTraffic = EETimedVehicleNetworkFunctionalFlow::carriedBackgroundTraffic;
      out backgroundCarrierIdentityReport;
    }
    flow from carryCompetingBackgroundTraffic.backgroundCarrierIdentityReport to recordTimedNetworkIdentity.backgroundCarrierIdentityReport;

    action checkTimedDrivingCommand : EETimedCheckDrivingCommand {
      in carriedCommand;
      in localClockReading;
      out validCommand;
      out checkIdentityReport;
    }
    flow from carryTimedDrivingCommand.carriedCommand to checkTimedDrivingCommand.carriedCommand;
    flow from synchronizeNodeClocks.localClockReading to checkTimedDrivingCommand.localClockReading;
    flow from synchronizeNodeClocks.clockSyncIdentityReport to recordTimedNetworkIdentity.clockSyncIdentityReport;
    flow from checkTimedDrivingCommand.checkIdentityReport to recordTimedNetworkIdentity.checkIdentityReport;

    action applyTimedDrivingCommand : EETimedApplyDrivingCommand {
      in validCommand;
      out appliedCommand = EETimedVehicleNetworkFunctionalFlow::appliedCommand;
    }
    flow from checkTimedDrivingCommand.validCommand to applyTimedDrivingCommand.validCommand;
  }

  action eeTimedVehicleNetworkFunctionalFlow : EETimedVehicleNetworkFunctionalFlow;

  /* The system process: the timed vehicle network between the context elements */

  action def EETimedVehicleNetworkSystemProcess {
    doc /*
     * One run of the timed vehicle network in operation, as a process. Its six
     * participants bind by reference to the parts of the phase 2 operational
     * context, so the increment keeps one context. Each participant owns and
     * performs its own functions as a swim lane. The command source gives each
     * driving command, and the Eclipse S-CORE path hands it to the timed
     * vehicle network. External vehicle-domain applications offer competing
     * non-safety background traffic at the competing-load boundary alongside
     * driving commands. The timed vehicle network performs its one functional
     * flow usage as a single action. The vehicle receives only applied
     * actuation commands or the stop response, and the non-actuation
     * destination receives only carried background traffic. Neither
     * destination sends anything back.
     *
     * Temporal sequence across competing load, clock offset and faults: before
     * the first driving command, the network records its timed network
     * identity. Driving commands arrive every 100 ms of simulation time with
     * up to 50 ms of simulation time spent before intake. Outside unshaped
     * control runs (SC-EE-010) and 300 ms delay-fault runs (SC-EE-012),
     * unaffected commands complete carriage, check and output commit within 20
     * ms of wall-clock time. In fault-free runs outside SC-EE-010, the
     * 99th-minus-50th-percentile carriage delay stays within 5 ms of
     * wall-clock time. Outside SC-EE-010, link loss, 300 ms delay faults and
     * clock-offset injection, synchronized compute-node clocks stay within 5
     * ms of wall-clock time. Without path link loss, the network carries at
     * least 80% of offered competing background traffic bytes separately to
     * the non-actuation destination. Under those bounds, worst-case observed
     * command age stays at 75 ms of simulation time within [-5 ms, +100 ms] of
     * simulation time. Consecutive valid arrival spacing stays at most 180 ms
     * of wall-clock time. Invalid or expired commands are never applied under
     * unshaped congestion (SC-EE-010) or +150 ms and -150 ms clock-offset
     * injection (SC-EE-011). The same holds under loss, corruption, 300 ms
     * delay or link loss (SC-EE-012). Once more than 200 ms of simulation time
     * pass on monotonic elapsed local time with no valid command reaching
     * actuation, actuation applies no later command. Actuation starts the stop
     * response later than 200 ms and at most 300 ms of simulation time after
     * last valid arrival or run start. That stop response holds until run end
     * with 4 m/s² deceleration, within REQ-DRIVING-020 tolerance, and last
     * valid steering angle or 0°. Every wall-clock limit holds for the
     * software testbed on its host kernel only; no element, transport or
     * technology is fixed here.
     */
    ref part commandSource : DrivingCommandSource = eeNetworkTimingOperationalContext::commandSource {
      doc /*
       * Phase 2 command source: gives each driving command at 100 ms of
       * simulation time cadence with its detection parts.
       */
      perform action giveTimedCommands : EETimedGiveDrivingCommand;
    }

    ref part scorePath : SCORECommandAndWarningPath = eeNetworkTimingOperationalContext::scorePath {
      doc /*
       * Phase 2 Eclipse S-CORE path: hands each driving command to the timed
       * vehicle network at the command boundary interface, with no exchange
       * beside it.
       */
      perform action handOverTimedCommands : EETimedCarryCommandOverSCORE;
    }

    ref part backgroundTrafficSource : VehicleDomainBackgroundTrafficSource = eeNetworkTimingOperationalContext::backgroundTrafficSource {
      doc /*
       * Phase 2 external vehicle-domain applications: offer competing
       * non-safety background traffic at the competing-load boundary interface
       * alongside driving commands.
       */
      perform action offerBackgroundTraffic : EETimedOfferCompetingBackgroundTraffic;
    }

    ref part timedVehicleNetwork : EETimedVehicleNetworkSystem = eeNetworkTimingOperationalContext::timedVehicleNetwork {
      doc /*
       * Phase 2 system of interest: performs its whole functional flow and
       * records timed network identity first. Outside SC-EE-010, link loss,
       * 300 ms delay faults and clock-offset injection, synchronizes
       * compute-node clocks within 5 ms of wall-clock time. Outside SC-EE-010
       * and 300 ms delay faults, unaffected commands finish carriage, check
       * and commit within 20 ms of wall-clock time. In fault-free runs outside
       * SC-EE-010, holds 99th-minus-50th-percentile carriage delay within 5 ms
       * of wall-clock time. Without path link loss, carries at least 80% of
       * competing background bytes separately. In every run, checks validity
       * across [-5 ms, +100 ms] of simulation time on the local node clock and
       * applies valid commands immediately. Once more than 200 ms of
       * simulation time pass on monotonic elapsed time with no valid command,
       * applies no later command. Starts the stop response from later than 200
       * ms to at most 300 ms of simulation time after last valid arrival or
       * run start. Holds 4 m/s² deceleration within REQ-DRIVING-020 tolerance
       * and last valid steering angle or 0° until run end.
       */
      perform eeTimedVehicleNetworkFunctionalFlow;
    }

    ref part vehicle : SubjectVehicle = eeNetworkTimingOperationalContext::vehicle {
      doc /*
       * Phase 2 subject vehicle: steering, acceleration and brakes move it by
       * what the actuation ECU gives it. Nothing flows back.
       */
      perform action moveTimedVehicle : EETimedMoveVehicle;
    }

    ref part nonActuationDestination : NonActuationTrafficDestination = eeNetworkTimingOperationalContext::nonActuationDestination {
      doc /*
       * Phase 2 non-actuation destination: receives only the carried competing
       * non-safety background traffic separately from actuation. Nothing flows
       * back.
       */
      perform action receiveBackgroundTraffic : EETimedReceiveNonActuationTraffic;
    }

    flow from commandSource.giveTimedCommands.drivingCommand to scorePath.handOverTimedCommands.drivingCommand;
    flow from scorePath.handOverTimedCommands.carriedCommand to timedVehicleNetwork.eeTimedVehicleNetworkFunctionalFlow.drivingCommand;
    flow from backgroundTrafficSource.offerBackgroundTraffic.backgroundTraffic to timedVehicleNetwork.eeTimedVehicleNetworkFunctionalFlow.competingTraffic;
    flow from timedVehicleNetwork.eeTimedVehicleNetworkFunctionalFlow.appliedCommand to vehicle.moveTimedVehicle.appliedCommand;
    flow from timedVehicleNetwork.eeTimedVehicleNetworkFunctionalFlow.carriedBackgroundTraffic to nonActuationDestination.receiveBackgroundTraffic.backgroundTraffic;
  }

  action eeTimedVehicleNetworkSystemProcess : EETimedVehicleNetworkSystemProcess;

  /* States */

  state def EETimedActuationStates {
    doc /*
     * The states of the actuation ECU in a run, governed by valid driving
     * commands reaching it and monotonic elapsed local absence time. It starts
     * with no valid command and applies valid commands while absence stays
     * within 200 ms of simulation time. Once entered, the stop response holds
     * until run end.
     */
    state timedNoValidCommandYet {
      doc /*
       * No valid driving command has reached the actuation ECU in this run.
       * applyTimedDrivingCommand gives the vehicle nothing (REQ-EE-021).
       */
    }
    state timedApplyingValidCommands {
      doc /*
       * applyTimedDrivingCommand applies each valid driving command upon
       * arrival check without queued delay within its carriage delay
       * (REQ-EE-019). It gives the vehicle only the steering angle and
       * acceleration of the last valid command it applied (REQ-EE-021). Any
       * invalid command, by the phase 5 term valid driving command, changes
       * nothing.
       */
    }
    state timedGivingStopResponse {
      doc /*
       * Entered once more than 200 ms of simulation time pass on monotonic
       * elapsed local time with no valid driving command reaching actuation.
       * From then on, applyTimedDrivingCommand applies no later driving
       * command. Until the stop response starts, it gives the steering angle
       * and acceleration of the last valid command applied, or nothing when
       * none was applied (REQ-EE-021). It starts the stop response later than
       * 200 ms and at most 300 ms of simulation time after last valid arrival
       * or run start (REQ-EE-022). That response holds until run end with 4
       * m/s² deceleration, within the tolerance of REQ-DRIVING-020, and last
       * valid steering angle or 0°.
       */
    }
    transition first timedNoValidCommandYet then timedApplyingValidCommands;  // the first valid driving command reaches
                                                                              // the actuation ECU within 200 ms of
                                                                              // simulation time after run start
    transition first timedNoValidCommandYet then timedGivingStopResponse;  // more than 200 ms of simulation time pass
                                                                           // on monotonic elapsed local time after run
                                                                           // start with no valid command reaching
                                                                           // actuation
    transition first timedApplyingValidCommands then timedGivingStopResponse;  // more than 200 ms of simulation time
                                                                               // pass on monotonic elapsed local time
                                                                               // after the last valid command with none
                                                                               // reaching actuation
  }

  /* The function whose behavior differs by state depends on it */

  dependency eeTimedApplyDependsOnNoValidCommandYetState
    from EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand
    to EETimedActuationStates::timedNoValidCommandYet;
  dependency eeTimedApplyDependsOnApplyingValidCommandsState
    from EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand
    to EETimedActuationStates::timedApplyingValidCommands;
  dependency eeTimedApplyDependsOnGivingStopResponseState
    from EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand
    to EETimedActuationStates::timedGivingStopResponse;

  /* The conceptual interfaces of the timed vehicle network */

  item def EETimedDrivingCommandInput :> DrivingCommandOutput {
    doc /*
     * The driving command as it reaches the command boundary interface of the
     * timed vehicle network. Reuses DrivingCommandOutput without adding
     * attributes: steering angle, acceleration and detection parts.
     */
  }

  item def EETimedActuationOutput :> DrivingCommand {
    doc /*
     * What the actuation ECU gives the vehicle: steering angle and
     * acceleration of the last valid command, or the stop response.
     * Deceleration appears as negative acceleration. It carries no detection
     * part.
     */
    attribute steeringAngle : ISQ::AngularMeasureValue;
    attribute acceleration : ISQ::AccelerationValue;
  }

  item def EETimedCompetingBackgroundTrafficInput :> CompetingBackgroundTraffic {
    doc /*
     * Competing non-safety background traffic offered at the competing-load
     * boundary interface alongside driving commands. Carries its offered
     * conceptual byte count; concrete traffic classes belong to phase 8.
     */
    attribute offeredByteCount : Natural;
  }

  item def EETimedCompetingBackgroundTrafficOutput :> CompetingBackgroundTraffic {
    doc /*
     * Carried competing non-safety background traffic leaving the
     * non-actuation boundary interface separately from actuation. Carries its
     * conceptual byte count for the 80% carriage criterion without path link
     * loss.
     */
    attribute carriedByteCount : Natural;
  }

  port def EETimedDrivingCommandInbound {
    doc /*
     * Input port of the driving command at the command boundary interface. The
     * Eclipse S-CORE path gives each driving command there.
     */
    in item drivingCommand : EETimedDrivingCommandInput;
  }

  port def EETimedCompetingTrafficInbound {
    doc /*
     * Input port of competing non-safety background traffic at the
     * competing-load boundary interface. External vehicle-domain applications
     * offer background flows there.
     */
    in item competingTraffic : EETimedCompetingBackgroundTrafficInput;
  }

  port def EETimedActuationOutbound {
    doc /*
     * Output port of applied actuation commands and the stop response at the
     * actuation boundary. The subject vehicle takes it and sends nothing back.
     */
    out item appliedCommand : EETimedActuationOutput;
  }

  port def EETimedBackgroundTrafficOutbound {
    doc /*
     * Output port of carried competing non-safety background traffic at the
     * non-actuation boundary interface. The non-actuation destination takes it
     * and sends nothing back.
     */
    out item carriedBackgroundTraffic : EETimedCompetingBackgroundTrafficOutput;
  }

  part def EETimedVehicleNetworkFunctionalBoundary :> EETimedVehicleNetworkSystem {
    doc /*
     * The timed vehicle network as a conceptual functional boundary. Declares
     * two input ports and two output ports matching the four phase 2 boundary
     * exchanges. Each item specializes its phase 2 or driver-assistance item
     * with ISQ quantities or natural counts and no signal catalogue. Performs
     * the one functional flow usage of the timed vehicle network.
     */
    port drivingCommandIn : EETimedDrivingCommandInbound;
    port competingTrafficIn : EETimedCompetingTrafficInbound;
    port actuationOut : EETimedActuationOutbound;
    port backgroundTrafficOut : EETimedBackgroundTrafficOutbound;

    perform eeTimedVehicleNetworkFunctionalFlow : EETimedVehicleNetworkFunctionalFlow {
      in item drivingCommand = drivingCommandIn.drivingCommand;
      in item competingTraffic = competingTrafficIn.competingTraffic;
      out item appliedCommand = actuationOut.appliedCommand;
      out item carriedBackgroundTraffic = backgroundTrafficOut.carriedBackgroundTraffic;
    }
  }

  /* Requirement-to-function allocations (allocatedTo) */

  comment eeTimedIdentityAllocations
    /*
     * recordTimedNetworkIdentity carries REQ-EE-023: timed network identity is
     * recorded before taking the first driving command of each run.
     */
  allocation eeTimedNetworkIdentityResponsibility
    allocate reqRecordTimedNetworkIdentity to EETimedVehicleNetworkFunctionalFlow::recordTimedNetworkIdentity;

  comment eeTimedClockSyncAllocations
    /*
     * synchronizeNodeClocks carries REQ-EE-018, a performance requirement
     * holding node clock offset within 5 ms in magnitude of wall-clock time.
     */
  allocation eeTimedNodeClockOffsetResponsibility
    allocate reqKeepNodeClockOffsetWithin5Ms to EETimedVehicleNetworkFunctionalFlow::synchronizeNodeClocks;

  comment eeTimedInputAllocations
    /*
     * takeTimedDrivingCommand carries REQ-EE-012, a design constraint on
     * command intake: driving commands enter only from the Eclipse S-CORE
     * path. Following INC-EE-001, intake is instantaneous boundary receipt,
     * while carryTimedDrivingCommand carries REQ-EE-014, REQ-EE-016,
     * REQ-EE-017 and REQ-EE-020.
     */
  allocation eeTimedTakeOnlyFromSCOREPathResponsibility
    allocate reqTakeCommandsOnlyFromSCOREPath to EETimedVehicleNetworkFunctionalFlow::takeTimedDrivingCommand;

  comment eeTimedCommandCarriageAllocations
    /*
     * carryTimedDrivingCommand carries REQ-EE-014 and REQ-EE-020, whose
     * detection-part analysis rests on phase 8. It also shares the
     * carriage-delay performance bounds REQ-EE-016 and REQ-EE-017 with
     * checking and application because carriage delay includes arrival check
     * and commit.
     */
  allocation eeTimedCarryUnaffectedCommandsResponsibility
    allocate reqCarryUnaffectedCommandsUnchanged to EETimedVehicleNetworkFunctionalFlow::carryTimedDrivingCommand;
  allocation eeTimedCarryDelayCeilingResponsibility
    allocate reqCarryCommandWithin20MsUnderShapedLoad to EETimedVehicleNetworkFunctionalFlow::carryTimedDrivingCommand;
  allocation eeTimedCarryDelaySpreadResponsibility
    allocate reqBoundDelaySpreadWithin5Ms to EETimedVehicleNetworkFunctionalFlow::carryTimedDrivingCommand;
  allocation eeTimedDetectionPartsResponsibility
    allocate reqPassDetectionPartsUnchangedUnderLoad to EETimedVehicleNetworkFunctionalFlow::carryTimedDrivingCommand;

  comment eeTimedBackgroundCarriageAllocations
    /*
     * carryCompetingBackgroundTraffic carries REQ-EE-015, delivering at least
     * 80% of offered competing background traffic bytes separately from
     * actuation.
     */
  allocation eeTimedCarryBackgroundTrafficResponsibility
    allocate reqCarryCompetingBackgroundTrafficAcrossBackbone to EETimedVehicleNetworkFunctionalFlow::carryCompetingBackgroundTraffic;

  comment eeTimedActuationAllocations
    /*
     * checkTimedDrivingCommand and applyTimedDrivingCommand share REQ-EE-016,
     * REQ-EE-017, REQ-EE-019 and REQ-EE-021 for bounded arrival check,
     * local-clock validity, immediate application and last-valid output
     * soundness. applyTimedDrivingCommand alone carries REQ-EE-022 for
     * monotonic elapsed-absence stop-response onset.
     */
  allocation eeTimedCheckDelayCeilingResponsibility
    allocate reqCarryCommandWithin20MsUnderShapedLoad to EETimedVehicleNetworkFunctionalFlow::checkTimedDrivingCommand;
  allocation eeTimedApplyDelayCeilingResponsibility
    allocate reqCarryCommandWithin20MsUnderShapedLoad to EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand;
  allocation eeTimedCheckDelaySpreadResponsibility
    allocate reqBoundDelaySpreadWithin5Ms to EETimedVehicleNetworkFunctionalFlow::checkTimedDrivingCommand;
  allocation eeTimedApplyDelaySpreadResponsibility
    allocate reqBoundDelaySpreadWithin5Ms to EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand;
  allocation eeTimedCheckValidCommandResponsibility
    allocate reqApplyValidCommandsUnderClockOffsetAndLoad to EETimedVehicleNetworkFunctionalFlow::checkTimedDrivingCommand;
  allocation eeTimedApplyValidCommandResponsibility
    allocate reqApplyValidCommandsUnderClockOffsetAndLoad to EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand;
  allocation eeTimedCheckLastValidCommandResponsibility
    allocate reqGiveOnlyLastValidCommandUnderLoad to EETimedVehicleNetworkFunctionalFlow::checkTimedDrivingCommand;
  allocation eeTimedGiveLastValidCommandResponsibility
    allocate reqGiveOnlyLastValidCommandUnderLoad to EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand;
  allocation eeTimedStopResponseResponsibility
    allocate reqStartStopResponseAfter200MsUnderLoad to EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand;

  /* Views */

  concern eeTimedVehicleNetworkFunctionsConcern : FunctionalBehaviorConcern {
    doc /*
     * System architects and verification engineers need the functions of the
     * timed vehicle network and each phase 5 requirement mapped to its
     * carrying functions. Phase 7 assigns those functions to logical elements,
     * and phase 10 verifies each requirement on them.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  view eeNetworkTimingFunctionBreakdownView {
    viewpoint eeTimedFunctionBreakdownViewpoint : SystemFunctionalBreakdownStructureViewpoint {
      frame eeTimedVehicleNetworkFunctionsConcern;
    }
    expose eeTimedVehicleNetworkFunctionalFlow;
    render asTreeDiagram;
  }

  view eeNetworkTimingRequirementFunctionMatrixView : MVD::MatrixView {
    viewpoint eeTimedRequirementFunctionViewpoint : SystemRequirementTraceabilityViewpoint {
      frame eeTimedVehicleNetworkFunctionsConcern;
    }
    view :>> rowView {
      expose reqTimedTopologyExtendsZonalRoutes;
      expose reqTakeCommandsOnlyFromSCOREPath;
      expose reqIsolateActiveRouteAndBackgroundPath;
      expose reqCarryUnaffectedCommandsUnchanged;
      expose reqCarryCompetingBackgroundTrafficAcrossBackbone;
      expose reqCarryCommandWithin20MsUnderShapedLoad;
      expose reqBoundDelaySpreadWithin5Ms;
      expose reqKeepNodeClockOffsetWithin5Ms;
      expose reqApplyValidCommandsUnderClockOffsetAndLoad;
      expose reqPassDetectionPartsUnchangedUnderLoad;
      expose reqGiveOnlyLastValidCommandUnderLoad;
      expose reqStartStopResponseAfter200MsUnderLoad;
      expose reqRecordTimedNetworkIdentity;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose eeTimedVehicleNetworkFunctionalFlow::recordTimedNetworkIdentity;
      expose eeTimedVehicleNetworkFunctionalFlow::synchronizeNodeClocks;
      expose eeTimedVehicleNetworkFunctionalFlow::takeTimedDrivingCommand;
      expose eeTimedVehicleNetworkFunctionalFlow::carryTimedDrivingCommand;
      expose eeTimedVehicleNetworkFunctionalFlow::carryCompetingBackgroundTraffic;
      expose eeTimedVehicleNetworkFunctionalFlow::checkTimedDrivingCommand;
      expose eeTimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_EENetworkTimingFunctionalArchitecture::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  /* The timed vehicle network in operation as a process */

  view eeNetworkTimingSystemProcessView : ActionFlowView {
    viewpoint eeTimedSystemProcessViewpoint : SystemProcessViewpoint {
      frame eeTimingClockBehaviorConcern;
      frame eeCompetingLoadExchangeConcern;
    }
    expose EETimedVehicleNetworkSystemProcess::*;
    expose EETimedVehicleNetworkSystemProcess::commandSource::*;
    expose EETimedVehicleNetworkSystemProcess::scorePath::*;
    expose EETimedVehicleNetworkSystemProcess::backgroundTrafficSource::*;
    expose EETimedVehicleNetworkSystemProcess::timedVehicleNetwork::*;
    expose EETimedVehicleNetworkSystemProcess::vehicle::*;
    expose EETimedVehicleNetworkSystemProcess::nonActuationDestination::*;
    attribute showAnnotationRows = false;
    attribute maxCompartmentEntries = 0;
  }

  /* The states, and the function that depends on them */

  concern eeTimedActuationStatesConcern : SystemStateConcern {
    doc /*
     * Safety experts and systems engineers need the states of the actuation
     * ECU in a run and the function whose behavior differs in each. States
     * span before the first valid command, applying valid commands, and once
     * more than 200 ms of simulation time pass without a valid command.
     */
    subject;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  view eeNetworkTimingStateTableView : TVD::TableView {
    viewpoint eeTimedStateTableViewpoint : SystemStateViewpoint {
      frame eeTimedActuationStatesConcern;
    }
    expose EETimedActuationStates::timedNoValidCommandYet;
    expose EETimedActuationStates::timedApplyingValidCommands;
    expose EETimedActuationStates::timedGivingStopResponse;
    filter @ SysML::StateUsage;
    attribute :>> maxRowHeight = 300;
    view State :> columnViews {
      attribute :>> featureToRender = CT::declaredName;
    }
    view DependentFunctions :> columnViews {
      attribute :>> featureToRender = CT::documentation;
      attribute :>> columnWidth = 360;
    }
  }

  /* The conceptual interfaces of the timed vehicle network */

  concern eeTimedVehicleNetworkInterfaceConcern : FunctionalInterfaceConcern {
    doc /*
     * Systems engineers and software developers need the conceptual interfaces
     * of the timed vehicle network before phase 7 allocates functions and
     * phase 8 places software. Each boundary port states its item, direction
     * and specialized item; signal typing starts in phase 8.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view eeNetworkTimingFunctionalInterfaceView {
    viewpoint eeTimedFunctionalInterfaceViewpoint : SystemInterfaceDefinitionViewpoint {
      frame eeTimedVehicleNetworkInterfaceConcern;
    }
    expose EETimedActuationOutbound;
    expose EETimedBackgroundTrafficOutbound;
    expose EETimedCompetingTrafficInbound;
    expose EETimedDrivingCommandInbound;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}
