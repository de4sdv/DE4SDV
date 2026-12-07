/*
 * Living 150% E/E vehicle-network logical architecture (SAF Conceptual Domain,
 * ADR 0030): five hardware-agnostic logical elements allocating all seven
 * system functions.
 *
 * Refactor-equivalence provenance (ADR 0029): consolidated by inspection from
 * INC-EE-001 (BL-EE-001-P11, commit 95d63671) and INC-EE-002 (BL-EE-002-P11,
 * commit eb23f669) anchored at tag baseline/pre-mbple-consolidation-2026-12
 * (commit 1ff71fdc) and configuration-management/baselines/bl-ee-001-p11.md
 * and bl-ee-002-p11.md. Retained verdicts stay bound to their executed
 * pre-refactor commits; no fresh runtime execution is claimed here.
 */

package DE4SDV_EEVehicleNetworkLogicalArchitecture {
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_TraceVocabulary::LogicalArchitecture;
  private import DE4SDV_EEVehicleNetworkFunctionalArchitecture::EEVehicleNetworkFunctionalBoundary;
  private import DE4SDV_EEVehicleNetworkFunctionalArchitecture::EEVehicleNetworkFunctionalFlow;
  private import DE4SDV_EEVehicleNetworkFunctionalArchitecture::eeVehicleNetworkFunctionalFlow;
  private import DE4SDV_EEVehicleNetworkFunctionalArchitecture::EEDrivingCommandInbound;
  private import DE4SDV_EEVehicleNetworkFunctionalArchitecture::EECompetingTrafficInbound;
  private import DE4SDV_EEVehicleNetworkFunctionalArchitecture::EEActuationOutbound;
  private import DE4SDV_EEVehicleNetworkFunctionalArchitecture::EEBackgroundTrafficOutbound;
  private import DE4SDV_EEVehicleNetworkFunctionalArchitecture::EEElementIdentityReport;
  private import DE4SDV_EEVehicleNetworkFunctionalArchitecture::EELocalClockReading;
  private import DE4SDV_DriverAssistanceOperationalContext::DrivingCommand;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* ─── The ports of the exchanges inside the timed vehicle network ─── */

  port def EECarriedCommandOutbound {
    doc /*
     * Output port for carried driving commands. The timed command carrier gives
     * the timed actuation end each driving command that it carries. Each part
     * stays as the path that carries it there gives it.
     */
    out item eeCarriedCommand : DrivingCommand;
  }
  port def EECarriedCommandInbound {
    doc /*
     * Input port for carried driving commands. The timed actuation end takes
     * each driving command that reaches it. It judges each command there by the
     * phase 5 term valid driving command.
     */
    in item eeCarriedCommand : DrivingCommand;
  }
  port def EELocalClockReadingOutbound {
    doc /*
     * Output port for local node clock readings. The node clock synchronizer
     * gives the timed actuation end the current local node clock reading on the
     * simulation-time epoch.
     */
    out item eeLocalClockReading : EELocalClockReading;
  }
  port def EELocalClockReadingInbound {
    doc /*
     * Input port for local node clock readings. The timed actuation end takes
     * the current local node clock reading for command-age validity checking
     * across [-5 ms, +100 ms] of simulation time.
     */
    in item eeLocalClockReading : EELocalClockReading;
  }
  port def EEElementIdentityReportOutbound {
    doc /*
     * Output port for a startup identity report. A logical element gives its
     * startup identity report to the timed identity recorder before the first
     * driving command of each run is taken.
     */
    out item eeElementIdentityReport : EEElementIdentityReport;
  }
  port def EEElementIdentityReportInbound {
    doc /*
     * Input port for a startup identity report. The timed identity recorder
     * takes the startup identity report of another logical element before the
     * first driving command of each run is taken.
     */
    in item eeElementIdentityReport : EEElementIdentityReport;
  }

  /* ─── The five logical elements of the timed vehicle network ─── */

  part def EEIdentityRecorder {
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
    port eeCarrierIdentityIn : EEElementIdentityReportInbound;
    port eeBackgroundIdentityIn : EEElementIdentityReportInbound;
    port eeClockSyncIdentityIn : EEElementIdentityReportInbound;
    port eeActuationIdentityIn : EEElementIdentityReportInbound;
  }

  part def EEClockSynchronizer {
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
    port eeLocalClockOut : EELocalClockReadingOutbound;
    port eeClockSyncIdentityOut : EEElementIdentityReportOutbound;
  }

  part def EECommandCarrier {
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
    port eeCommandIn : EEDrivingCommandInbound;
    port eeCarriedCommandOut : EECarriedCommandOutbound;
    port eeCarrierIdentityOut : EEElementIdentityReportOutbound;
  }

  part def EEBackgroundCarrier {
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
    port eeCompetingTrafficIn : EECompetingTrafficInbound;
    port eeBackgroundTrafficOut : EEBackgroundTrafficOutbound;
    port eeBackgroundIdentityOut : EEElementIdentityReportOutbound;
  }

  part def EEActuationEnd {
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
    port eeCarriedCommandIn : EECarriedCommandInbound;
    port eeLocalClockIn : EELocalClockReadingInbound;
    port eeActuationOut : EEActuationOutbound;
    port eeActuationIdentityOut : EEElementIdentityReportOutbound;
  }

  /* ─── The timed vehicle network one level inside its boundary ─── */

  #LogicalArchitecture part def EEVehicleNetworkLogicalSystem :> EEVehicleNetworkFunctionalBoundary {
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
     * or signal catalogue. eeVehicleNetworkLogicalSystem is its usage for
     * the views, which draw usages. It depicts the context's
     * vehicleNetwork, whose definition EEVehicleNetworkLogicalSystem
     * specializes, and is bound to nothing.
     */
    part eeIdentityRecorder : EEIdentityRecorder;
    part eeClockSynchronizer : EEClockSynchronizer;
    part eeCommandCarrier : EECommandCarrier;
    part eeBackgroundCarrier : EEBackgroundCarrier;
    part eeActuationEnd : EEActuationEnd;

    // The boundary items, delegated from the inherited ports of phase 6.
    connection eeCommandToCarrierDelegation
      connect drivingCommandIn to eeCommandCarrier.eeCommandIn;
    connection eeCompetingToBackgroundDelegation
      connect competingTrafficIn to eeBackgroundCarrier.eeCompetingTrafficIn;
    connection eeActuationFromEndDelegation
      connect eeActuationEnd.eeActuationOut to actuationOut;
    connection eeBackgroundFromCarrierDelegation
      connect eeBackgroundCarrier.eeBackgroundTrafficOut to backgroundTrafficOut;

    // The exchanges between the logical elements.
    connection eeCarriedCommandExchange
      connect eeCommandCarrier.eeCarriedCommandOut to eeActuationEnd.eeCarriedCommandIn;
    connection eeLocalClockExchange
      connect eeClockSynchronizer.eeLocalClockOut to eeActuationEnd.eeLocalClockIn;
    connection eeCarrierIdentityExchange
      connect eeCommandCarrier.eeCarrierIdentityOut to eeIdentityRecorder.eeCarrierIdentityIn;
    connection eeBackgroundIdentityExchange
      connect eeBackgroundCarrier.eeBackgroundIdentityOut to eeIdentityRecorder.eeBackgroundIdentityIn;
    connection eeClockSyncIdentityExchange
      connect eeClockSynchronizer.eeClockSyncIdentityOut to eeIdentityRecorder.eeClockSyncIdentityIn;
    connection eeActuationIdentityExchange
      connect eeActuationEnd.eeActuationIdentityOut to eeIdentityRecorder.eeActuationIdentityIn;
  }

  part eeVehicleNetworkLogicalSystem : EEVehicleNetworkLogicalSystem {
    doc /*
     * The timed vehicle network as the views draw it: the one usage of the
     * logical definition. It depicts the context's vehicleNetwork and is
     * bound to nothing.
     */
  }

  /* ─── Function-to-logical-element allocations (allocatedTo) ─── */

  allocation eeRecordNetworkIdentityAllocation
    allocate EEVehicleNetworkFunctionalFlow::recordNetworkIdentity
    to EEVehicleNetworkLogicalSystem::eeIdentityRecorder;
  allocation eeSynchronizeNodeClocksAllocation
    allocate EEVehicleNetworkFunctionalFlow::synchronizeNodeClocks
    to EEVehicleNetworkLogicalSystem::eeClockSynchronizer;
  allocation eeTakeDrivingCommandAllocation
    allocate EEVehicleNetworkFunctionalFlow::takeDrivingCommand
    to EEVehicleNetworkLogicalSystem::eeCommandCarrier;
  allocation eeCarryDrivingCommandAllocation
    allocate EEVehicleNetworkFunctionalFlow::carryDrivingCommand
    to EEVehicleNetworkLogicalSystem::eeCommandCarrier;
  allocation eeCarryCompetingBackgroundTrafficAllocation
    allocate EEVehicleNetworkFunctionalFlow::carryCompetingBackgroundTraffic
    to EEVehicleNetworkLogicalSystem::eeBackgroundCarrier;
  allocation eeCheckDrivingCommandAllocation
    allocate EEVehicleNetworkFunctionalFlow::checkDrivingCommand
    to EEVehicleNetworkLogicalSystem::eeActuationEnd;
  allocation eeApplyDrivingCommandAllocation
    allocate EEVehicleNetworkFunctionalFlow::applyDrivingCommand
    to EEVehicleNetworkLogicalSystem::eeActuationEnd;

  /* ─── Views ─── */

  concern eeVehicleNetworkLogicalStructureConcern : ConceptualStructureConcern {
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

  view eeVehicleNetworkLogicalStructureView {
    viewpoint eeLogicalStructureViewpoint : SystemStructureDefinitionViewpoint {
      frame eeVehicleNetworkLogicalStructureConcern;
    }
    expose eeVehicleNetworkLogicalSystem;
    expose eeVehicleNetworkLogicalSystem::eeIdentityRecorder;
    expose eeVehicleNetworkLogicalSystem::eeClockSynchronizer;
    expose eeVehicleNetworkLogicalSystem::eeCommandCarrier;
    expose eeVehicleNetworkLogicalSystem::eeBackgroundCarrier;
    expose eeVehicleNetworkLogicalSystem::eeActuationEnd;
    filter not (@ SysML::AllocationUsage);
    render asTreeDiagram;
  }

  concern eeVehicleNetworkFunctionMappingConcern : ConceptualFunctionMappingConcern {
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

  view eeVehicleNetworkFunctionMappingView : MVD::MatrixView {
    viewpoint eeFunctionMappingViewpoint : SystemFunctionMappingViewpoint {
      frame eeVehicleNetworkFunctionMappingConcern;
    }
    view :>> rowView {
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
    view :>> columnView {
      expose EEVehicleNetworkLogicalSystem::eeIdentityRecorder;
      expose EEVehicleNetworkLogicalSystem::eeClockSynchronizer;
      expose EEVehicleNetworkLogicalSystem::eeCommandCarrier;
      expose EEVehicleNetworkLogicalSystem::eeBackgroundCarrier;
      expose EEVehicleNetworkLogicalSystem::eeActuationEnd;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_EEVehicleNetworkLogicalArchitecture::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  concern eeVehicleNetworkInternalExchangeConcern : ConceptualInternalExchangeConcern {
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

  view eeVehicleNetworkInternalExchangeView {
    viewpoint eeInternalExchangeViewpoint : SystemInternalExchangeViewpoint {
      frame eeVehicleNetworkInternalExchangeConcern;
    }
    expose eeVehicleNetworkLogicalSystem;
    expose eeVehicleNetworkLogicalSystem::**;
    filter not (@ SysML::AllocationUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    render asInterconnectionDiagram;
  }
}
