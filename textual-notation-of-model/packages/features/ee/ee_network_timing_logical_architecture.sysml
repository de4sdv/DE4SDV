/*
 * DE4SDV E/E vehicle-network timing logical architecture.
 *
 * INC-EE-002, phase 7: the logical architecture of the timed vehicle network.
 * Which technology-independent logical elements realize the seven functions of
 * phase 6?
 *
 * The decomposition subject is the system of interest one level inside its
 * phase 6 functional boundary. EETimedVehicleNetworkLogicalSystem specializes
 * EETimedVehicleNetworkFunctionalBoundary under the LogicalArchitecture anchor,
 * keeps its four boundary ports, and owns five logical elements. All five phase
 * 2 context elements stay outside and undivided. Functions stay in phase 6, and
 * native untyped allocations (allocatedTo) assign each function to its carrying
 * logical element. An allocation assigns responsibility only; it makes no
 * realization, deployment, safety or runtime claim.
 *
 * Five logical elements carry seven functions (owner decision of 2026-12-05).
 * Functions share a logical element when nothing asks for separate placement.
 * They split where a requirement constrains an exchange, confines a path, or
 * demands survival when another part fails. The timed command carrier takes
 * each driving command at the command boundary interface and carries it to the
 * actuation end. Nothing asks command intake and command carriage to sit apart.
 * The timed actuation end checks each arriving command against the local clock
 * reading and applies each valid command until the stop response starts. It
 * stands apart from the timed command carrier and the node clock synchronizer
 * because carriage and clock limits constrain their outputs. By REQ-EE-022, the
 * stop response starts on monotonic local time once more than 200 ms of
 * simulation time pass without a valid command. Checking stays with application
 * because phase 5 judges validity at the end of the active route and both
 * functions share REQ-EE-016, REQ-EE-017, REQ-EE-019 and REQ-EE-021. The
 * background traffic carrier stands alone because REQ-EE-013 confines competing
 * background traffic to the background path. Phase 6 puts zero flow from
 * background carriage into command checking or actuation. The node clock
 * synchronizer stands alone because REQ-EE-011 spans all four nodes and
 * REQ-EE-018 bounds clock offset across them. In SC-EE-011, clock-offset
 * injection disturbs its clock reading. The timed identity recorder stands
 * alone because REQ-EE-023 binds build and configuration identity across all
 * four other logical elements before the first driving command.
 *
 * Four boundary delegations link the inherited ports to the elements that take
 * or provide their items. By REQ-EE-012, the driving command delegates to the
 * timed command carrier alone. Inside, carried driving commands run from the
 * timed command carrier to the timed actuation end under REQ-EE-014,
 * REQ-EE-016, REQ-EE-017 and REQ-EE-020. Local clock readings run from the node
 * clock synchronizer to the timed actuation end under REQ-EE-018, REQ-EE-019
 * and REQ-EE-021. Each of the four non-recorder elements sends one startup
 * identity report (EETimedElementIdentityReport) to the timed identity recorder
 * before the first driving command. No connection links the background traffic
 * carrier to command carriage, clock synchronization or actuation. REQ-EE-011
 * and REQ-EE-013 constrain the topology, routes, traffic-shaping placement and
 * path confinement. Phase 8 carries both requirements by the elements that it
 * places on the routes. Nothing here names a platform, process, transport,
 * shaping discipline, clock protocol or signal catalogue.
 */
package DE4SDV_EENetworkTimingLogicalArchitecture {
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_TraceVocabulary::LogicalArchitecture;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedVehicleNetworkFunctionalBoundary;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedVehicleNetworkFunctionalFlow;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::eeTimedVehicleNetworkFunctionalFlow;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedDrivingCommandInbound;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedCompetingTrafficInbound;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedActuationOutbound;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedBackgroundTrafficOutbound;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedElementIdentityReport;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedLocalClockReading;
  private import DE4SDV_DriverAssistanceOperationalContext::DrivingCommand;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* ─── The ports of the exchanges inside the timed vehicle network ─── */

  port def EETimedCarriedCommandOutbound {
    doc /*
     * Output port for carried driving commands. The timed command carrier gives
     * the timed actuation end each driving command that it carries. Each part
     * stays as the path that carries it there gives it.
     */
    out item eeTimedCarriedCommand : DrivingCommand;
  }
  port def EETimedCarriedCommandInbound {
    doc /*
     * Input port for carried driving commands. The timed actuation end takes
     * each driving command that reaches it. It judges each command there by the
     * phase 5 term valid driving command.
     */
    in item eeTimedCarriedCommand : DrivingCommand;
  }
  port def EETimedLocalClockReadingOutbound {
    doc /*
     * Output port for local node clock readings. The node clock synchronizer
     * gives the timed actuation end the current local node clock reading on the
     * simulation-time epoch.
     */
    out item eeTimedLocalClockReading : EETimedLocalClockReading;
  }
  port def EETimedLocalClockReadingInbound {
    doc /*
     * Input port for local node clock readings. The timed actuation end takes
     * the current local node clock reading for command-age validity checking
     * across [-5 ms, +100 ms] of simulation time.
     */
    in item eeTimedLocalClockReading : EETimedLocalClockReading;
  }
  port def EETimedElementIdentityReportOutbound {
    doc /*
     * Output port for a startup identity report. A logical element gives its
     * startup identity report to the timed identity recorder before the first
     * driving command of each run is taken.
     */
    out item eeTimedElementIdentityReport : EETimedElementIdentityReport;
  }
  port def EETimedElementIdentityReportInbound {
    doc /*
     * Input port for a startup identity report. The timed identity recorder
     * takes the startup identity report of another logical element before the
     * first driving command of each run is taken.
     */
    in item eeTimedElementIdentityReport : EETimedElementIdentityReport;
  }

  /* ─── The five logical elements of the timed vehicle network ─── */

  part def EETimedIdentityRecorder {
    doc /*
     * Carries the recording of the timed network identity (REQ-EE-023). Before
     * the first driving command of each run is taken, this element records the
     * timed network identity defined in phase 5. The record binds the active
     * route, topology, repository commit, source diff, configuration file
     * digests and external runtime settings verbatim. It covers software,
     * traffic-shaping configuration and clock configuration across all four
     * other logical elements, so recording stands alone. It takes one startup
     * identity report from each of the four other logical elements before the
     * first driving command. It gives nothing to another logical element. Phase
     * 8 realizes this element and its startup order in the software of the
     * timed vehicle network.
     */
    port eeTimedCarrierIdentityIn : EETimedElementIdentityReportInbound;
    port eeTimedBackgroundIdentityIn : EETimedElementIdentityReportInbound;
    port eeTimedClockSyncIdentityIn : EETimedElementIdentityReportInbound;
    port eeTimedActuationIdentityIn : EETimedElementIdentityReportInbound;
  }

  part def EETimedClockSynchronizer {
    doc /*
     * Carries node clock synchronization across the four nodes of the topology
     * (REQ-EE-018). Outside unshaped control runs (SC-EE-010), it holds clock
     * offset within 5 ms in magnitude of wall-clock time. That bound follows
     * the phase 5 term clock offset. It applies without link loss, a 300 ms
     * delay fault or clock-offset injection. It gives the timed actuation end
     * the current local node clock reading on the simulation-time epoch,
     * including under SC-EE-011 clock-offset injection. It stands alone because
     * REQ-EE-011 spans all four nodes and SC-EE-011 disturbs its clock output
     * while actuation keeps running on monotonic elapsed time. It takes nothing
     * from another logical element and sends its startup identity report to the
     * timed identity recorder before the first command. Phase 8 realizes this
     * element across the four nodes separately from System 2 controls and
     * selects the clock-synchronization mechanism.
     */
    port eeTimedLocalClockOut : EETimedLocalClockReadingOutbound;
    port eeTimedClockSyncIdentityOut : EETimedElementIdentityReportOutbound;
  }

  part def EETimedCommandCarrier {
    doc /*
     * Carries the taking and the carriage of driving commands (REQ-EE-012,
     * REQ-EE-014, REQ-EE-016, REQ-EE-017 and REQ-EE-020). At the command
     * boundary interface, it takes each driving command from the path that
     * carries it there, and from nowhere else. It takes each command at the
     * simulation time and wall-clock time at which that path gives it. Outside
     * unshaped control runs (SC-EE-010), it carries each driving command
     * unaffected by a fault once, in order, with all five parts unchanged. It
     * passes on the issue time, sequence count and check value as received
     * without computing any detection part anew. Outside SC-EE-010 and 300 ms
     * delay faults, it shares the 20 ms wall-clock carriage-delay ceiling and,
     * in fault-free runs, the 5 ms wall-clock delay-spread bound. Nothing asks
     * instantaneous intake and carriage to sit apart, so both functions share
     * one logical element. It takes nothing from another logical element and
     * sends its startup identity report to the timed identity recorder before
     * the first command. Phase 8 realizes it on the active-route elements
     * constrained by REQ-EE-011 and REQ-EE-013, and selects the traffic-shaping
     * discipline.
     */
    port eeTimedCommandIn : EETimedDrivingCommandInbound;
    port eeTimedCarriedCommandOut : EETimedCarriedCommandOutbound;
    port eeTimedCarrierIdentityOut : EETimedElementIdentityReportOutbound;
  }

  part def EETimedBackgroundCarrier {
    doc /*
     * Carries competing non-safety background traffic across the background
     * path (REQ-EE-015). Without path link loss, it carries at least 80% of
     * offered competing background traffic bytes from the competing-load
     * boundary interface to the non-actuation boundary interface. It stands
     * alone because REQ-EE-013 confines competing background traffic to the
     * background path. Phase 6 puts zero flow from background carriage into
     * command checking or actuation. No connection links this element to the
     * timed command carrier, the node clock synchronizer or the timed actuation
     * end. It takes nothing from another logical element and sends its startup
     * identity report to the timed identity recorder before the first driving
     * command. Phase 8 realizes it on the elements of the background path and
     * selects the traffic-shaping discipline and traffic classes.
     */
    port eeTimedCompetingTrafficIn : EETimedCompetingTrafficInbound;
    port eeTimedBackgroundTrafficOut : EETimedBackgroundTrafficOutbound;
    port eeTimedBackgroundIdentityOut : EETimedElementIdentityReportOutbound;
  }

  part def EETimedActuationEnd {
    doc /*
     * Carries command checking and actuation output to the subject vehicle
     * (REQ-EE-016, REQ-EE-017, REQ-EE-019, REQ-EE-021 and REQ-EE-022). By the
     * phase 5 term valid driving command, it checks the check value and
     * sequence count of each arriving command. It also checks issue time
     * against the local node clock reading across [-5 ms, +100 ms] of
     * simulation time. It applies each valid command upon arrival check without
     * queued delay within its carriage delay, and applies nothing in place of
     * an invalid command. Outside SC-EE-010 and 300 ms delay faults, it shares
     * the 20 ms wall-clock carriage-delay ceiling because carriage delay covers
     * check and commit. In fault-free runs outside SC-EE-010, it also shares
     * the 5 ms wall-clock delay-spread bound. Until the stop response starts,
     * it gives the vehicle only the last valid steering angle and acceleration,
     * and nothing before the first. It tracks absence on monotonic elapsed
     * local time independent of synchronized clock-offset steps. Once more than
     * 200 ms of simulation time pass with no valid command reaching it, it
     * applies no later command. It starts the stop response later than 200 ms
     * and at most 300 ms of simulation time after last valid arrival or run
     * start. That response holds until run end. Checking and application share
     * REQ-EE-016, REQ-EE-017, REQ-EE-019 and REQ-EE-021 at the end of the
     * active route, so both share one logical element. It stands apart from
     * command carriage and clock synchronization because it keeps working when
     * carriage delivers nothing or clock offset exceeds tolerance. It sends its
     * startup identity report to the timed identity recorder before the first
     * command and gives nothing else to another logical element. Phase 8
     * realizes it on the last element that a driving command reaches.
     */
    port eeTimedCarriedCommandIn : EETimedCarriedCommandInbound;
    port eeTimedLocalClockIn : EETimedLocalClockReadingInbound;
    port eeTimedActuationOut : EETimedActuationOutbound;
    port eeTimedActuationIdentityOut : EETimedElementIdentityReportOutbound;
  }

  /* ─── The timed vehicle network one level inside its boundary ─── */

  #LogicalArchitecture part def EETimedVehicleNetworkLogicalSystem :> EETimedVehicleNetworkFunctionalBoundary {
    doc /*
     * The timed vehicle network of phase 2, one level inside the phase 6
     * functional boundary, with five logical elements and ten connections. The
     * four inherited boundary ports delegate to the logical elements that take
     * or provide their items. The driving command delegates to the timed
     * command carrier alone, and applied commands leave from the timed
     * actuation end. Competing background traffic delegates into and out of the
     * background traffic carrier with zero connection to command carriage,
     * clock synchronization or actuation. Inside, carried driving commands run
     * from the timed command carrier to the timed actuation end. Local clock
     * readings run from the node clock synchronizer to the timed actuation end.
     * Each of the four non-recorder elements sends one startup identity report
     * to the timed identity recorder before the first driving command. The
     * timed identity recorder gives nothing to another logical element, and no
     * driving command runs back from the timed actuation end. This definition
     * names no platform, process, transport, shaping discipline, clock protocol
     * or signal catalogue. eeTimedVehicleNetworkLogicalSystem is its usage for
     * the views, which draw usages. It depicts the context's
     * timedVehicleNetwork, whose definition EETimedVehicleNetworkLogicalSystem
     * specializes, and is bound to nothing.
     */
    part eeTimedIdentityRecorder : EETimedIdentityRecorder;
    part eeTimedClockSynchronizer : EETimedClockSynchronizer;
    part eeTimedCommandCarrier : EETimedCommandCarrier;
    part eeTimedBackgroundCarrier : EETimedBackgroundCarrier;
    part eeTimedActuationEnd : EETimedActuationEnd;

    // The boundary items, delegated from the inherited ports of phase 6.
    connection eeTimedCommandToCarrierDelegation
      connect drivingCommandIn to eeTimedCommandCarrier.eeTimedCommandIn;
    connection eeTimedCompetingToBackgroundDelegation
      connect competingTrafficIn to eeTimedBackgroundCarrier.eeTimedCompetingTrafficIn;
    connection eeTimedActuationFromEndDelegation
      connect eeTimedActuationEnd.eeTimedActuationOut to actuationOut;
    connection eeTimedBackgroundFromCarrierDelegation
      connect eeTimedBackgroundCarrier.eeTimedBackgroundTrafficOut to backgroundTrafficOut;

    // The exchanges between the logical elements.
    connection eeTimedCarriedCommandExchange
      connect eeTimedCommandCarrier.eeTimedCarriedCommandOut to eeTimedActuationEnd.eeTimedCarriedCommandIn;
    connection eeTimedLocalClockExchange
      connect eeTimedClockSynchronizer.eeTimedLocalClockOut to eeTimedActuationEnd.eeTimedLocalClockIn;
    connection eeTimedCarrierIdentityExchange
      connect eeTimedCommandCarrier.eeTimedCarrierIdentityOut to eeTimedIdentityRecorder.eeTimedCarrierIdentityIn;
    connection eeTimedBackgroundIdentityExchange
      connect eeTimedBackgroundCarrier.eeTimedBackgroundIdentityOut to eeTimedIdentityRecorder.eeTimedBackgroundIdentityIn;
    connection eeTimedClockSyncIdentityExchange
      connect eeTimedClockSynchronizer.eeTimedClockSyncIdentityOut to eeTimedIdentityRecorder.eeTimedClockSyncIdentityIn;
    connection eeTimedActuationIdentityExchange
      connect eeTimedActuationEnd.eeTimedActuationIdentityOut to eeTimedIdentityRecorder.eeTimedActuationIdentityIn;
  }

  part eeTimedVehicleNetworkLogicalSystem : EETimedVehicleNetworkLogicalSystem {
    doc /*
     * The timed vehicle network as the views draw it: the one usage of the
     * logical definition. It depicts the context's timedVehicleNetwork and is
     * bound to nothing.
     */
  }

  /* ─── Function-to-logical-element allocations (allocatedTo) ─── */

  allocation eeTimedRecordNetworkIdentityAllocation
    allocate EETimedVehicleNetworkFunctionalFlow::recordTimedNetworkIdentity
    to EETimedVehicleNetworkLogicalSystem::eeTimedIdentityRecorder;
  allocation eeTimedSynchronizeNodeClocksAllocation
    allocate EETimedVehicleNetworkFunctionalFlow::synchronizeNodeClocks
    to EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer;
  allocation eeTimedTakeDrivingCommandAllocation
    allocate EETimedVehicleNetworkFunctionalFlow::takeTimedDrivingCommand
    to EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier;
  allocation eeTimedCarryDrivingCommandAllocation
    allocate EETimedVehicleNetworkFunctionalFlow::carryTimedDrivingCommand
    to EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier;
  allocation eeTimedCarryCompetingBackgroundTrafficAllocation
    allocate EETimedVehicleNetworkFunctionalFlow::carryCompetingBackgroundTraffic
    to EETimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier;
  allocation eeTimedCheckDrivingCommandAllocation
    allocate EETimedVehicleNetworkFunctionalFlow::checkTimedDrivingCommand
    to EETimedVehicleNetworkLogicalSystem::eeTimedActuationEnd;
  allocation eeTimedApplyDrivingCommandAllocation
    allocate EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand
    to EETimedVehicleNetworkLogicalSystem::eeTimedActuationEnd;

  /* ─── Views ─── */

  concern eeTimedVehicleNetworkLogicalStructureConcern : ConceptualStructureConcern {
    doc /*
     * System architects and software developers need the logical elements of
     * the timed vehicle network one level inside its functional boundary.
     * Before phase 8 allocates each logical element to physical and software
     * elements, they need to see which logical elements exist. They also need
     * each element's responsibility, its ports and why each stands alone.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view eeNetworkTimingLogicalStructureView {
    viewpoint eeTimedLogicalStructureViewpoint : SystemStructureDefinitionViewpoint {
      frame eeTimedVehicleNetworkLogicalStructureConcern;
    }
    expose eeTimedVehicleNetworkLogicalSystem;
    expose eeTimedVehicleNetworkLogicalSystem::eeTimedIdentityRecorder;
    expose eeTimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer;
    expose eeTimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier;
    expose eeTimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier;
    expose eeTimedVehicleNetworkLogicalSystem::eeTimedActuationEnd;
    filter not (@ SysML::AllocationUsage);
    render asTreeDiagram;
  }

  concern eeTimedVehicleNetworkFunctionMappingConcern : ConceptualFunctionMappingConcern {
    doc /*
     * System architects and verification engineers need each function of phase
     * 6 allocated to the logical element that carries it. They also need each
     * logical element to carry a function before phase 8 allocates logical
     * elements and phase 10 verifies their requirements.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  view eeNetworkTimingFunctionMappingView : MVD::MatrixView {
    viewpoint eeTimedFunctionMappingViewpoint : SystemFunctionMappingViewpoint {
      frame eeTimedVehicleNetworkFunctionMappingConcern;
    }
    view :>> rowView {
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
    view :>> columnView {
      expose EETimedVehicleNetworkLogicalSystem::eeTimedIdentityRecorder;
      expose EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer;
      expose EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier;
      expose EETimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier;
      expose EETimedVehicleNetworkLogicalSystem::eeTimedActuationEnd;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_EENetworkTimingLogicalArchitecture::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  concern eeTimedVehicleNetworkInternalExchangeConcern : ConceptualInternalExchangeConcern {
    doc /*
     * Systems engineers and software developers need the exchanges of the timed
     * vehicle network between its logical elements, each carried item and its
     * direction. Carried driving commands run from the timed command carrier to
     * the timed actuation end under REQ-EE-014, REQ-EE-016, REQ-EE-017 and
     * REQ-EE-020. Absence of a valid command past 200 ms of simulation time
     * starts the stop response (REQ-EE-022). Local clock readings run from the
     * node clock synchronizer to the timed actuation end under REQ-EE-018,
     * REQ-EE-019 and REQ-EE-021. Four startup identity reports run to the timed
     * identity recorder for REQ-EE-023 before the first driving command. Four
     * boundary delegations connect the inherited ports and keep one
     * driving-command input (REQ-EE-012). Zero connections link the background
     * traffic carrier to command carriage, clock synchronization or actuation.
     * Phase 8 places these exchanges on the routes and background path.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view eeNetworkTimingInternalExchangeView {
    viewpoint eeTimedInternalExchangeViewpoint : SystemInternalExchangeViewpoint {
      frame eeTimedVehicleNetworkInternalExchangeConcern;
    }
    expose eeTimedVehicleNetworkLogicalSystem;
    expose eeTimedVehicleNetworkLogicalSystem::**;
    filter not (@ SysML::AllocationUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    render asInterconnectionDiagram;
  }
}
