/*
 * Living 150% E/E vehicle-network functional architecture (seven system
 * functions, actuation state machine, and requirement-to-function allocations).
 *
 * Refactor-equivalence provenance (ADR 0029): consolidated by inspection from
 * INC-EE-001 (BL-EE-001-P11, commit 95d63671) and INC-EE-002 (BL-EE-002-P11,
 * commit eb23f669) anchored at tag baseline/pre-mbple-consolidation-2026-12
 * (commit 1ff71fdc) and configuration-management/baselines/bl-ee-001-p11.md
 * and bl-ee-002-p11.md. Retained verdicts stay bound to their executed
 * pre-refactor commits; no fresh runtime execution is claimed here.
 */

package DE4SDV_EEVehicleNetworkFunctionalArchitecture {
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_EEVehicleNetworkSystem::EEVehicleNetworkSystem;
  private import DE4SDV_EEVehicleNetworkSystem::eeCompetingLoadExchangeConcern;
  private import DE4SDV_EEVehicleNetworkSystem::eeClockBehaviorConcern;
  private import DE4SDV_EEVehicleNetworkOperationalContext::CompetingBackgroundTraffic;
  private import DE4SDV_EEVehicleNetworkOperationalContext::NonActuationTrafficDestination;
  private import DE4SDV_EEVehicleNetworkOperationalContext::VehicleDomainBackgroundTrafficSource;
  private import DE4SDV_EEVehicleNetworkOperationalContext::eeVehicleNetworkOperationalContext;
  private import DE4SDV_EEVehicleNetworkOperationalContext::DrivingCommandSource;
  private import DE4SDV_DriverAssistanceOperationalContext::DrivingCommand;
  private import DE4SDV_DriverAssistanceOperationalContext::SCORECommandAndWarningPath;
  private import DE4SDV_OperationalContext::SubjectVehicle;
  private import DE4SDV_DriverAssistanceFunctionalArchitecture::DrivingCommandOutput;
  private import DE4SDV_EEVehicleNetworkNeedsRequirements::*;
  private import ScalarValues::Natural;
  private import SAF_Viewpoints::*;
  private import StandardViewDefinitions::*;
  private import SysideViews::**;
  private import Views::*;

  /* The items the functions exchange inside the timed vehicle network */

  item def EENetworkIdentityRecord {
    doc /*
     * The timed network identity record of one run, by the phase 5 term timed
     * network identity. Recorded before the timed vehicle network takes the
     * first driving command of the run.
     */
  }

  item def EEElementIdentityReport {
    doc /*
     * Startup identity report of an internal function group, sent to
     * recordNetworkIdentity before taking the first driving command.
     * Carries topology, active route, commit, source diff, configuration file
     * digests and external runtime settings verbatim; it is no vehicle signal.
     */
  }

  item def EELocalClockReading {
    doc /*
     * Local node clock reading on the simulation-time epoch provided by
     * synchronizeNodeClocks to checkDrivingCommand for command-age
     * validity evaluation. Carries a conceptual ISQ duration value and is no
     * vehicle signal or protocol timestamp.
     */
    attribute localTime : ISQ::DurationValue;
  }

  /* The functions of the context elements of phase 2 */

  action def EEContextFunction {
    doc /*
     * A behavior of a phase 2 context element while the timed vehicle network
     * operates. It lies outside the timed vehicle network scope: the network
     * does not provide it and no phase 5 requirement allocates to it.
     */
  }

  action def EEGiveDrivingCommand :> EEContextFunction {
    doc /*
     * The command source: gives each driving command at 100 ms of simulation
     * time cadence with its steering angle, acceleration and detection parts.
     */
    out drivingCommand : DrivingCommand;
  }

  action def EECarryCommandOverSCORE :> EEContextFunction {
    doc /*
     * The Eclipse S-CORE path: hands each driving command to the timed vehicle
     * network at the command boundary interface, with no exchange beside it.
     */
    in drivingCommand : DrivingCommand;
    out carriedCommand : DrivingCommand;
  }

  action def EEOfferCompetingBackgroundTraffic :> EEContextFunction {
    doc /*
     * External vehicle-domain applications: offer competing non-safety
     * background traffic onto the timed vehicle network at the competing-load
     * boundary interface alongside driving commands.
     */
    out backgroundTraffic : CompetingBackgroundTraffic;
  }

  action def EEMoveVehicle :> EEContextFunction {
    doc /*
     * The subject vehicle: steering, acceleration and brakes move it by what
     * the actuation ECU gives it. Nothing flows back to the timed vehicle
     * network.
     */
    in appliedCommand : DrivingCommand;
  }

  action def EEReceiveNonActuationTraffic :> EEContextFunction {
    doc /*
     * The non-actuation destination: receives only the carried competing
     * non-safety background traffic at the non-actuation boundary interface.
     * Nothing flows back to the timed vehicle network.
     */
    in backgroundTraffic : CompetingBackgroundTraffic;
  }

  /* Functions */

  action def EERecordNetworkIdentity {
    doc /*
     * Records the timed network identity of each run before taking the first
     * driving command. Takes startup identity reports from
     * carryDrivingCommand, carryCompetingBackgroundTraffic,
     * synchronizeNodeClocks and checkDrivingCommand across intake,
     * carriage, clock synchronization and actuation. Does so before the first
     * command so that each verdict binds active route, topology, commit,
     * source diff and configuration file digests. Also records every runtime
     * setting read from outside a file verbatim, including traffic-shaping and
     * clock configuration.
     */
    in commandCarrierIdentityReport : EEElementIdentityReport;
    in backgroundCarrierIdentityReport : EEElementIdentityReport;
    in clockSyncIdentityReport : EEElementIdentityReport;
    in checkIdentityReport : EEElementIdentityReport;
    out identityRecord : EENetworkIdentityRecord;
  }

  action def EESynchronizeNodeClocks {
    doc /*
     * Synchronizes local node clocks across the four compute nodes relative to
     * the central computer network node's local node clock. Outside unshaped
     * control runs (SC-EE-010), holds absolute clock offset within 5 ms of
     * wall-clock time. That bound applies in runs without link loss, a 300 ms
     * delay fault or clock-offset injection. Exposes the actuation node's
     * current local node clock reading to checkDrivingCommand, including
     * under SC-EE-011 clock-offset injection. Sends its startup identity
     * report to recordNetworkIdentity before the first command. Logical
     * element allocation stays open for phase 7. Concrete
     * clock-synchronization mechanism stays open for phase 8.
     */
    out localClockReading : EELocalClockReading;
    out clockSyncIdentityReport : EEElementIdentityReport;
  }

  action def EETakeDrivingCommand {
    doc /*
     * Takes each driving command at the command boundary interface as the
     * Eclipse S-CORE path gives it there, at its simulation time and
     * wall-clock time. Takes driving commands from nowhere else. Hands each
     * taken command straight to carryDrivingCommand.
     */
    in drivingCommand : DrivingCommand;
    out takenCommand : DrivingCommand;
  }

  action def EECarryDrivingCommand {
    doc /*
     * Outside unshaped control runs (SC-EE-010), carries each driving command
     * unaffected by a fault once, in order and with all five parts unchanged.
     * Passes on the issue time, sequence count and check value as received
     * without computing any detection part anew. Outside unshaped control runs
     * (SC-EE-010) and 300 ms delay-fault runs (SC-EE-012), shares the 20 ms
     * wall-clock carriage-delay ceiling including arrival check and output
     * commit. In fault-free runs outside unshaped control runs (SC-EE-010),
     * shares the 5 ms wall-clock 99th-minus-50th-percentile carriage-delay
     * spread. Sends its startup identity report to recordNetworkIdentity
     * before the first command; concrete shaping discipline stays open for
     * phase 8.
     */
    in takenCommand : DrivingCommand;
    out carriedCommand : DrivingCommand;
    out commandCarrierIdentityReport : EEElementIdentityReport;
  }

  action def EECarryCompetingBackgroundTraffic {
    doc /*
     * Carries at least 80% of offered competing non-safety background traffic
     * bytes from the competing-load boundary to the non-actuation boundary
     * without path link loss. Has no flow to command checking or actuation
     * output. Sends its startup identity report to recordNetworkIdentity
     * before the first driving command.
     */
    in competingTraffic : CompetingBackgroundTraffic;
    out carriedBackgroundTraffic : CompetingBackgroundTraffic;
    out backgroundCarrierIdentityReport : EEElementIdentityReport;
  }

  action def EECheckDrivingCommand {
    doc /*
     * Decides by the phase 5 term valid driving command whether each driving
     * command reaching the actuation ECU is valid. Checks the check value and
     * checks sequence count one more than reference count. Checks issue time
     * against the local node clock reading across [-5 ms, +100 ms] of
     * simulation time. Shares the 20 ms wall-clock carriage-delay ceiling
     * outside SC-EE-010 and 300 ms delay-fault runs because carriage delay
     * includes arrival check. Shares the 5 ms wall-clock delay-spread bound in
     * fault-free runs outside SC-EE-010. Passes each valid command to
     * applyDrivingCommand, passes nothing for invalid commands, and sends
     * its startup identity report to recordNetworkIdentity.
     */
    in carriedCommand : DrivingCommand;
    in localClockReading : EELocalClockReading;
    out validCommand : DrivingCommand;
    out checkIdentityReport : EEElementIdentityReport;
  }

  action def EEApplyDrivingCommand {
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

  action def EEVehicleNetworkFunctionalFlow {
    doc /*
     * The timed vehicle network broken into seven functions and their internal
     * items. Driving commands enter from the Eclipse S-CORE path and leave as
     * applied actuation commands or the stop response. Competing background
     * traffic enters at the competing-load boundary and leaves at the
     * non-actuation boundary with no flow into command checking or actuation.
     * synchronizeNodeClocks feeds local clock readings only to
     * checkDrivingCommand, leaving applyDrivingCommand on monotonic
     * elapsed absence. recordNetworkIdentity runs before taking the first
     * driving command using startup identity reports from carriage, background
     * carriage, clock synchronization and checking.
     */
    in item drivingCommand : DrivingCommand;
    in item competingTraffic : CompetingBackgroundTraffic;
    out item appliedCommand : DrivingCommand;
    out item carriedBackgroundTraffic : CompetingBackgroundTraffic;

    action recordNetworkIdentity : EERecordNetworkIdentity {
      in commandCarrierIdentityReport;
      in backgroundCarrierIdentityReport;
      in clockSyncIdentityReport;
      in checkIdentityReport;
      out identityRecord;
    }

    action synchronizeNodeClocks : EESynchronizeNodeClocks {
      out localClockReading;
      out clockSyncIdentityReport;
    }

    action takeDrivingCommand : EETakeDrivingCommand {
      in drivingCommand = EEVehicleNetworkFunctionalFlow::drivingCommand;
      out takenCommand;
    }
    first recordNetworkIdentity then takeDrivingCommand;

    action carryDrivingCommand : EECarryDrivingCommand {
      in takenCommand;
      out carriedCommand;
      out commandCarrierIdentityReport;
    }
    flow from takeDrivingCommand.takenCommand to carryDrivingCommand.takenCommand;
    flow from carryDrivingCommand.commandCarrierIdentityReport to recordNetworkIdentity.commandCarrierIdentityReport;

    action carryCompetingBackgroundTraffic : EECarryCompetingBackgroundTraffic {
      in competingTraffic = EEVehicleNetworkFunctionalFlow::competingTraffic;
      out carriedBackgroundTraffic = EEVehicleNetworkFunctionalFlow::carriedBackgroundTraffic;
      out backgroundCarrierIdentityReport;
    }
    flow from carryCompetingBackgroundTraffic.backgroundCarrierIdentityReport to recordNetworkIdentity.backgroundCarrierIdentityReport;

    action checkDrivingCommand : EECheckDrivingCommand {
      in carriedCommand;
      in localClockReading;
      out validCommand;
      out checkIdentityReport;
    }
    flow from carryDrivingCommand.carriedCommand to checkDrivingCommand.carriedCommand;
    flow from synchronizeNodeClocks.localClockReading to checkDrivingCommand.localClockReading;
    flow from synchronizeNodeClocks.clockSyncIdentityReport to recordNetworkIdentity.clockSyncIdentityReport;
    flow from checkDrivingCommand.checkIdentityReport to recordNetworkIdentity.checkIdentityReport;

    action applyDrivingCommand : EEApplyDrivingCommand {
      in validCommand;
      out appliedCommand = EEVehicleNetworkFunctionalFlow::appliedCommand;
    }
    flow from checkDrivingCommand.validCommand to applyDrivingCommand.validCommand;
  }

  action eeVehicleNetworkFunctionalFlow : EEVehicleNetworkFunctionalFlow;

  /* The system process: the timed vehicle network between the context elements */

  action def EEVehicleNetworkSystemProcess {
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
    ref part commandSource : DrivingCommandSource = eeVehicleNetworkOperationalContext::commandSource {
      doc /*
       * Phase 2 command source: gives each driving command at 100 ms of
       * simulation time cadence with its detection parts.
       */
      perform action giveCommands : EEGiveDrivingCommand;
    }

    ref part scorePath : SCORECommandAndWarningPath = eeVehicleNetworkOperationalContext::scorePath {
      doc /*
       * Phase 2 Eclipse S-CORE path: hands each driving command to the timed
       * vehicle network at the command boundary interface, with no exchange
       * beside it.
       */
      perform action handOverCommands : EECarryCommandOverSCORE;
    }

    ref part backgroundTrafficSource : VehicleDomainBackgroundTrafficSource = eeVehicleNetworkOperationalContext::backgroundTrafficSource {
      doc /*
       * Phase 2 external vehicle-domain applications: offer competing
       * non-safety background traffic at the competing-load boundary interface
       * alongside driving commands.
       */
      perform action offerBackgroundTraffic : EEOfferCompetingBackgroundTraffic;
    }

    ref part vehicleNetwork : EEVehicleNetworkSystem = eeVehicleNetworkOperationalContext::vehicleNetwork {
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
      perform eeVehicleNetworkFunctionalFlow;
    }

    ref part vehicle : SubjectVehicle = eeVehicleNetworkOperationalContext::vehicle {
      doc /*
       * Phase 2 subject vehicle: steering, acceleration and brakes move it by
       * what the actuation ECU gives it. Nothing flows back.
       */
      perform action moveVehicle : EEMoveVehicle;
    }

    ref part nonActuationDestination : NonActuationTrafficDestination = eeVehicleNetworkOperationalContext::nonActuationDestination {
      doc /*
       * Phase 2 non-actuation destination: receives only the carried competing
       * non-safety background traffic separately from actuation. Nothing flows
       * back.
       */
      perform action receiveBackgroundTraffic : EEReceiveNonActuationTraffic;
    }

    flow from commandSource.giveCommands.drivingCommand to scorePath.handOverCommands.drivingCommand;
    flow from scorePath.handOverCommands.carriedCommand to vehicleNetwork.eeVehicleNetworkFunctionalFlow.drivingCommand;
    flow from backgroundTrafficSource.offerBackgroundTraffic.backgroundTraffic to vehicleNetwork.eeVehicleNetworkFunctionalFlow.competingTraffic;
    flow from vehicleNetwork.eeVehicleNetworkFunctionalFlow.appliedCommand to vehicle.moveVehicle.appliedCommand;
    flow from vehicleNetwork.eeVehicleNetworkFunctionalFlow.carriedBackgroundTraffic to nonActuationDestination.receiveBackgroundTraffic.backgroundTraffic;
  }

  action eeVehicleNetworkSystemProcess : EEVehicleNetworkSystemProcess;

  /* States */

  state def EEActuationStates {
    doc /*
     * The states of the actuation ECU in a run, governed by valid driving
     * commands reaching it and monotonic elapsed local absence time. It starts
     * with no valid command and applies valid commands while absence stays
     * within 200 ms of simulation time. Once entered, the stop response holds
     * until run end.
     */
    state noValidCommandYet {
      doc /*
       * No valid driving command has reached the actuation ECU in this run.
       * applyDrivingCommand gives the vehicle nothing (REQ-EE-021).
       */
    }
    state applyingValidCommands {
      doc /*
       * applyDrivingCommand applies each valid driving command upon
       * arrival check without queued delay within its carriage delay
       * (REQ-EE-019). It gives the vehicle only the steering angle and
       * acceleration of the last valid command it applied (REQ-EE-021). Any
       * invalid command, by the phase 5 term valid driving command, changes
       * nothing.
       */
    }
    state givingStopResponse {
      doc /*
       * Entered once more than 200 ms of simulation time pass on monotonic
       * elapsed local time with no valid driving command reaching actuation.
       * From then on, applyDrivingCommand applies no later driving
       * command. Until the stop response starts, it gives the steering angle
       * and acceleration of the last valid command applied, or nothing when
       * none was applied (REQ-EE-021). It starts the stop response later than
       * 200 ms and at most 300 ms of simulation time after last valid arrival
       * or run start (REQ-EE-022). That response holds until run end with 4
       * m/s² deceleration, within the tolerance of REQ-DRIVING-020, and last
       * valid steering angle or 0°.
       */
    }
    transition first noValidCommandYet then applyingValidCommands;  // the first valid driving command reaches
                                                                              // the actuation ECU within 200 ms of
                                                                              // simulation time after run start
    transition first noValidCommandYet then givingStopResponse;  // more than 200 ms of simulation time pass
                                                                           // on monotonic elapsed local time after run
                                                                           // start with no valid command reaching
                                                                           // actuation
    transition first applyingValidCommands then givingStopResponse;  // more than 200 ms of simulation time
                                                                               // pass on monotonic elapsed local time
                                                                               // after the last valid command with none
                                                                               // reaching actuation
  }

  /* The function whose behavior differs by state depends on it */

  dependency eeApplyDependsOnNoValidCommandYetState
    from EEVehicleNetworkFunctionalFlow::applyDrivingCommand
    to EEActuationStates::noValidCommandYet;
  dependency eeApplyDependsOnApplyingValidCommandsState
    from EEVehicleNetworkFunctionalFlow::applyDrivingCommand
    to EEActuationStates::applyingValidCommands;
  dependency eeApplyDependsOnGivingStopResponseState
    from EEVehicleNetworkFunctionalFlow::applyDrivingCommand
    to EEActuationStates::givingStopResponse;

  /* The conceptual interfaces of the timed vehicle network */

  item def EEDrivingCommandInput :> DrivingCommandOutput {
    doc /*
     * The driving command as it reaches the command boundary interface of the
     * timed vehicle network. Reuses DrivingCommandOutput without adding
     * attributes: steering angle, acceleration and detection parts.
     */
  }

  item def EEActuationOutput :> DrivingCommand {
    doc /*
     * What the actuation ECU gives the vehicle: steering angle and
     * acceleration of the last valid command, or the stop response.
     * Deceleration appears as negative acceleration. It carries no detection
     * part.
     */
    attribute steeringAngle : ISQ::AngularMeasureValue;
    attribute acceleration : ISQ::AccelerationValue;
  }

  item def EECompetingBackgroundTrafficInput :> CompetingBackgroundTraffic {
    doc /*
     * Competing non-safety background traffic offered at the competing-load
     * boundary interface alongside driving commands. Carries its offered
     * conceptual byte count; concrete traffic classes belong to phase 8.
     */
    attribute offeredByteCount : Natural;
  }

  item def EECompetingBackgroundTrafficOutput :> CompetingBackgroundTraffic {
    doc /*
     * Carried competing non-safety background traffic leaving the
     * non-actuation boundary interface separately from actuation. Carries its
     * conceptual byte count for the 80% carriage criterion without path link
     * loss.
     */
    attribute carriedByteCount : Natural;
  }

  port def EEDrivingCommandInbound {
    doc /*
     * Input port of the driving command at the command boundary interface. The
     * Eclipse S-CORE path gives each driving command there.
     */
    in item drivingCommand : EEDrivingCommandInput;
  }

  port def EECompetingTrafficInbound {
    doc /*
     * Input port of competing non-safety background traffic at the
     * competing-load boundary interface. External vehicle-domain applications
     * offer background flows there.
     */
    in item competingTraffic : EECompetingBackgroundTrafficInput;
  }

  port def EEActuationOutbound {
    doc /*
     * Output port of applied actuation commands and the stop response at the
     * actuation boundary. The subject vehicle takes it and sends nothing back.
     */
    out item appliedCommand : EEActuationOutput;
  }

  port def EEBackgroundTrafficOutbound {
    doc /*
     * Output port of carried competing non-safety background traffic at the
     * non-actuation boundary interface. The non-actuation destination takes it
     * and sends nothing back.
     */
    out item carriedBackgroundTraffic : EECompetingBackgroundTrafficOutput;
  }

  part def EEVehicleNetworkFunctionalBoundary :> EEVehicleNetworkSystem {
    doc /*
     * The timed vehicle network as a conceptual functional boundary. Declares
     * two input ports and two output ports matching the four phase 2 boundary
     * exchanges. Each item specializes its phase 2 or driver-assistance item
     * with ISQ quantities or natural counts and no signal catalogue. Performs
     * the one functional flow usage of the timed vehicle network.
     */
    port drivingCommandIn : EEDrivingCommandInbound;
    port competingTrafficIn : EECompetingTrafficInbound;
    port actuationOut : EEActuationOutbound;
    port backgroundTrafficOut : EEBackgroundTrafficOutbound;

    perform eeVehicleNetworkFunctionalFlow : EEVehicleNetworkFunctionalFlow {
      in item drivingCommand = drivingCommandIn.drivingCommand;
      in item competingTraffic = competingTrafficIn.competingTraffic;
      out item appliedCommand = actuationOut.appliedCommand;
      out item carriedBackgroundTraffic = backgroundTrafficOut.carriedBackgroundTraffic;
    }
  }

  /* Requirement-to-function allocations (allocatedTo) */

  comment eeIdentityAllocations
    /*
     * recordNetworkIdentity carries REQ-EE-023: timed network identity is
     * recorded before taking the first driving command of each run.
     */
  allocation eeNetworkIdentityResponsibility
    allocate reqRecordNetworkIdentity to EEVehicleNetworkFunctionalFlow::recordNetworkIdentity;

  comment eeClockSyncAllocations
    /*
     * synchronizeNodeClocks carries REQ-EE-018, a performance requirement
     * holding node clock offset within 5 ms in magnitude of wall-clock time.
     */
  allocation eeNodeClockOffsetResponsibility
    allocate reqKeepNodeClockOffsetWithin5Ms to EEVehicleNetworkFunctionalFlow::synchronizeNodeClocks;

  comment eeInputAllocations
    /*
     * takeDrivingCommand carries REQ-EE-012, a design constraint on
     * command intake: driving commands enter only from the Eclipse S-CORE
     * path. Following INC-EE-001, intake is instantaneous boundary receipt,
     * while carryDrivingCommand carries REQ-EE-014, REQ-EE-016,
     * REQ-EE-017 and REQ-EE-020.
     */
  allocation eeTakeOnlyFromSCOREPathResponsibility
    allocate reqTakeCommandsOnlyFromSCOREPath to EEVehicleNetworkFunctionalFlow::takeDrivingCommand;

  comment eeCommandCarriageAllocations
    /*
     * carryDrivingCommand carries REQ-EE-014 and REQ-EE-020, whose
     * detection-part analysis rests on phase 8. It also shares the
     * carriage-delay performance bounds REQ-EE-016 and REQ-EE-017 with
     * checking and application because carriage delay includes arrival check
     * and commit.
     */
  allocation eeCarryUnaffectedCommandsResponsibility
    allocate reqCarryUnaffectedCommandsUnchanged to EEVehicleNetworkFunctionalFlow::carryDrivingCommand;
  allocation eeCarryDelayCeilingResponsibility
    allocate reqCarryCommandWithin20MsUnderShapedLoad to EEVehicleNetworkFunctionalFlow::carryDrivingCommand;
  allocation eeCarryDelaySpreadResponsibility
    allocate reqBoundDelaySpreadWithin5Ms to EEVehicleNetworkFunctionalFlow::carryDrivingCommand;
  allocation eeDetectionPartsResponsibility
    allocate reqPassDetectionPartsUnchangedUnderLoad to EEVehicleNetworkFunctionalFlow::carryDrivingCommand;

  comment eeBackgroundCarriageAllocations
    /*
     * carryCompetingBackgroundTraffic carries REQ-EE-015, delivering at least
     * 80% of offered competing background traffic bytes separately from
     * actuation.
     */
  allocation eeCarryBackgroundTrafficResponsibility
    allocate reqCarryCompetingBackgroundTrafficAcrossBackbone to EEVehicleNetworkFunctionalFlow::carryCompetingBackgroundTraffic;

  comment eeActuationAllocations
    /*
     * checkDrivingCommand and applyDrivingCommand share REQ-EE-016,
     * REQ-EE-017, REQ-EE-019 and REQ-EE-021 for bounded arrival check,
     * local-clock validity, immediate application and last-valid output
     * soundness. applyDrivingCommand alone carries REQ-EE-022 for
     * monotonic elapsed-absence stop-response onset.
     */
  allocation eeCheckDelayCeilingResponsibility
    allocate reqCarryCommandWithin20MsUnderShapedLoad to EEVehicleNetworkFunctionalFlow::checkDrivingCommand;
  allocation eeApplyDelayCeilingResponsibility
    allocate reqCarryCommandWithin20MsUnderShapedLoad to EEVehicleNetworkFunctionalFlow::applyDrivingCommand;
  allocation eeCheckDelaySpreadResponsibility
    allocate reqBoundDelaySpreadWithin5Ms to EEVehicleNetworkFunctionalFlow::checkDrivingCommand;
  allocation eeApplyDelaySpreadResponsibility
    allocate reqBoundDelaySpreadWithin5Ms to EEVehicleNetworkFunctionalFlow::applyDrivingCommand;
  allocation eeCheckValidCommandResponsibility
    allocate reqApplyValidCommandsUnderClockOffsetAndLoad to EEVehicleNetworkFunctionalFlow::checkDrivingCommand;
  allocation eeApplyValidCommandResponsibility
    allocate reqApplyValidCommandsUnderClockOffsetAndLoad to EEVehicleNetworkFunctionalFlow::applyDrivingCommand;
  allocation eeCheckLastValidCommandResponsibility
    allocate reqGiveOnlyLastValidCommandUnderLoad to EEVehicleNetworkFunctionalFlow::checkDrivingCommand;
  allocation eeGiveLastValidCommandResponsibility
    allocate reqGiveOnlyLastValidCommandUnderLoad to EEVehicleNetworkFunctionalFlow::applyDrivingCommand;
  allocation eeStopResponseResponsibility
    allocate reqStartStopResponseAfter200MsUnderLoad to EEVehicleNetworkFunctionalFlow::applyDrivingCommand;

  /* Views */

  concern eeVehicleNetworkFunctionsConcern : FunctionalBehaviorConcern {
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

  view eeVehicleNetworkFunctionBreakdownView {
    viewpoint eeFunctionBreakdownViewpoint : SystemFunctionalBreakdownStructureViewpoint {
      frame eeVehicleNetworkFunctionsConcern;
    }
    expose eeVehicleNetworkFunctionalFlow;
    render asTreeDiagram;
  }

  view eeVehicleNetworkRequirementFunctionMatrixView : MVD::MatrixView {
    viewpoint eeRequirementFunctionViewpoint : SystemRequirementTraceabilityViewpoint {
      frame eeVehicleNetworkFunctionsConcern;
    }
    view :>> rowView {
      expose reqTopologyExtendsZonalRoutes;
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
      expose reqRecordNetworkIdentity;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose eeVehicleNetworkFunctionalFlow::recordNetworkIdentity;
      expose eeVehicleNetworkFunctionalFlow::synchronizeNodeClocks;
      expose eeVehicleNetworkFunctionalFlow::takeDrivingCommand;
      expose eeVehicleNetworkFunctionalFlow::carryDrivingCommand;
      expose eeVehicleNetworkFunctionalFlow::carryCompetingBackgroundTraffic;
      expose eeVehicleNetworkFunctionalFlow::checkDrivingCommand;
      expose eeVehicleNetworkFunctionalFlow::applyDrivingCommand;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_EEVehicleNetworkFunctionalArchitecture::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  /* The timed vehicle network in operation as a process */

  view eeVehicleNetworkSystemProcessView : ActionFlowView {
    viewpoint eeSystemProcessViewpoint : SystemProcessViewpoint {
      frame eeClockBehaviorConcern;
      frame eeCompetingLoadExchangeConcern;
    }
    expose EEVehicleNetworkSystemProcess::*;
    expose EEVehicleNetworkSystemProcess::commandSource::*;
    expose EEVehicleNetworkSystemProcess::scorePath::*;
    expose EEVehicleNetworkSystemProcess::backgroundTrafficSource::*;
    expose EEVehicleNetworkSystemProcess::vehicleNetwork::*;
    expose EEVehicleNetworkSystemProcess::vehicle::*;
    expose EEVehicleNetworkSystemProcess::nonActuationDestination::*;
    attribute showAnnotationRows = false;
    attribute maxCompartmentEntries = 0;
  }

  /* The states, and the function that depends on them */

  concern eeActuationStatesConcern : SystemStateConcern {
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

  view eeVehicleNetworkStateTableView : TVD::TableView {
    viewpoint eeStateTableViewpoint : SystemStateViewpoint {
      frame eeActuationStatesConcern;
    }
    expose EEActuationStates::noValidCommandYet;
    expose EEActuationStates::applyingValidCommands;
    expose EEActuationStates::givingStopResponse;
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

  concern eeVehicleNetworkInterfaceConcern : FunctionalInterfaceConcern {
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

  view eeVehicleNetworkFunctionalInterfaceView {
    viewpoint eeFunctionalInterfaceViewpoint : SystemInterfaceDefinitionViewpoint {
      frame eeVehicleNetworkInterfaceConcern;
    }
    expose EEActuationOutbound;
    expose EEBackgroundTrafficOutbound;
    expose EECompetingTrafficInbound;
    expose EEDrivingCommandInbound;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}
