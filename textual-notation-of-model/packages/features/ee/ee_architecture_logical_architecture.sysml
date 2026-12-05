/*
 * DE4SDV E/E architecture logical architecture.
 *
 * INC-EE-001, phase 7: the logical architecture of the vehicle network.
 * What technology-independent logical elements realize the five functions
 * of phase 6?
 *
 * The decomposition subject is the system of interest itself, one level
 * below the functional boundary of phase 6: EEVehicleNetworkLogicalSystem
 * specializes EEVehicleNetworkFunctionalBoundary, so it keeps the two
 * boundary ports and gives the vehicle network an inside of three logical
 * elements. The context elements of phase 2 stay outside and undivided.
 * Functions stay where phase 6 put them; each is allocated to the logical
 * element that carries it by a native allocation (allocatedTo), a
 * responsibility assignment, not a realization, deployment or runtime
 * claim.
 *
 * Three logical elements for five functions (owner decision of
 * 2026-11-26). Functions share a logical element when nothing requires
 * them to be separately placeable, and split where a requirement
 * constrains the exchange between them or demands that one keeps working
 * when the other does not. The command carrier takes each driving command
 * at the boundary interface and carries it to the actuation end: nothing
 * asks the taking and the carrying to be placed apart. The actuation end
 * checks each driving command that reaches it and applies each valid one
 * until the stop response starts. It stands apart from the command
 * carrier: REQ-EE-004, REQ-EE-005 and REQ-EE-007 constrain the carriage
 * to it, and by REQ-EE-009 the stop response starts there once more than
 * 200 ms of simulation time pass with no valid driving command reaching
 * it, so it keeps working when the carriage delivers nothing. The check
 * stays with the application: phase 5 judges a driving command valid as
 * it reaches the end of its route, and the two functions share REQ-EE-006
 * and REQ-EE-008. The identity recorder stands alone because the record
 * covers the software and the configuration of both other logical
 * elements and comes before the first driving command of each run is
 * taken.
 *
 * The carried driving commands go from the command carrier to the
 * actuation end, and the three carriage requirements constrain that
 * exchange. REQ-EE-002 keeps one input: the boundary delegates the driving
 * command to the command carrier alone. REQ-EE-001 and REQ-EE-003
 * constrain the topology and the routes, so phase 8 carries them by the
 * elements that it places on the routes. Phase 6 left to phases 7 and 8
 * which element checks a driving command: here, the actuation end. Where
 * each element of the routes takes the simulation time stays with phase 8.
 * Nothing here names a computer, a process, a transport or a signal
 * catalogue.
 *
 * By the startup identity readback decision of 2026-11-29, the command
 * carrier and the actuation end each send a startup identity report
 * (EEElementIdentityReport) to the identity recorder before the first
 * driving command of each run is taken, so the identity recorder gathers
 * the build and configuration identity of both other logical elements
 * alongside its own for REQ-EE-010. Phase 6 still orders the record before
 * the first driving command by succession, and no driving command runs
 * back from the actuation end or into the command carrier from another
 * logical element.
 */
package DE4SDV_EEArchitectureLogicalArchitecture {
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_TraceVocabulary::LogicalArchitecture;
  private import DE4SDV_EEArchitectureFunctionalArchitecture::EEVehicleNetworkFunctionalBoundary;
  private import DE4SDV_EEArchitectureFunctionalArchitecture::EEVehicleNetworkFunctionalFlow;
  private import DE4SDV_EEArchitectureFunctionalArchitecture::eeVehicleNetworkFunctionalFlow;
  private import DE4SDV_EEArchitectureFunctionalArchitecture::EEDrivingCommandInbound;
  private import DE4SDV_EEArchitectureFunctionalArchitecture::EEActuationOutbound;
  private import DE4SDV_EEArchitectureFunctionalArchitecture::EEElementIdentityReport;
  private import DE4SDV_DriverAssistanceOperationalContext::DrivingCommand;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* ─── The ports of the exchanges inside the vehicle network ─── */

  port def EECarriedCommandOutbound {
    doc /*
     * Output port for carried driving commands. The command carrier gives the
     * actuation end each driving command that it carries. Each part stays as
     * the path gave it.
     */
    out item eeCarriedCommand : DrivingCommand;
  }
  port def EECarriedCommandInbound {
    doc /*
     * Input port for carried driving commands. The actuation end takes each
     * driving command that reaches it. It judges each command there by the
     * term valid driving command.
     */
    in item eeCarriedCommand : DrivingCommand;
  }
  port def EEElementIdentityReportOutbound {
    doc /*
     * Output port for a startup identity report. A logical element gives its
     * startup identity report to the identity recorder. It gives this report
     * before the first driving command of each run is taken (the startup
     * identity readback decision of 2026-11-29).
     */
    out item eeElementIdentityReport : EEElementIdentityReport;
  }
  port def EEElementIdentityReportInbound {
    doc /*
     * Input port for a startup identity report. The identity recorder takes
     * the startup identity report of another logical element. It takes this
     * report before the first driving command of each run is taken (the
     * startup identity readback decision of 2026-11-29).
     */
    in item eeElementIdentityReport : EEElementIdentityReport;
  }

  /* ─── The three logical elements of the vehicle network ─── */

  part def EEIdentityRecorder {
    doc /*
     * Carries the recording of the network identity. Before the first driving
     * command of each run is taken, this element records the network identity.
     * Phase 5 names the parts of that network identity one by one. Each
     * verdict then binds the route, the commit with its difference, the
     * configuration and the settings that ran. The record covers the software
     * and the configuration of both the command carrier and the actuation end.
     * Recording is therefore a responsibility of its own. Phase 8 realizes
     * this element, and its order before the first driving command, in the
     * software of the vehicle network. By the startup identity readback
     * decision of 2026-11-29, it takes startup identity reports from the
     * command carrier and the actuation end. It takes those reports before the
     * first driving command of each run is taken. It gives nothing to another
     * logical element.
     */
    port eeCarrierIdentityIn : EEElementIdentityReportInbound;
    port eeActuationIdentityIn : EEElementIdentityReportInbound;
  }

  part def EECommandCarrier {
    doc /*
     * Carries the taking and the carriage of the driving commands. At the
     * boundary interface, it takes each driving command as given by the path
     * that carries it there. It takes each command at the simulation time at
     * which that path gives it, and from nowhere else. It carries each driving
     * command to the actuation end once, in order, with each part as the path
     * gave it. It hands on the detection parts as it received them and
     * computes none of them anew. In a run without a fault, each driving
     * command reaches the actuation end within 50 ms of simulation time after
     * it is taken. Around a fault, the carrier goes on carrying each driving
     * command that the fault does not affect. Nothing asks the taking and the
     * carrying to be placed apart, so they share one logical element. It takes
     * nothing from another logical element. By the startup identity readback
     * decision of 2026-11-29, it gives its startup identity report to the
     * identity recorder. It gives this report before the first driving command
     * of each run is taken. Phase 8 realizes it on the elements that each
     * route passes, which REQ-EE-001 and REQ-EE-003 constrain.
     */
    port eeCommandIn : EEDrivingCommandInbound;
    port eeCarriedCommandOut : EECarriedCommandOutbound;
    port eeCarrierIdentityOut : EEElementIdentityReportOutbound;
  }

  part def EEActuationEnd {
    doc /*
     * Carries what the vehicle gets from the vehicle network. By the term
     * valid driving command, it decides whether each driving command that
     * reaches it is valid. It applies each valid command when it reaches it,
     * and applies nothing in place of an invalid one. It gives the vehicle the
     * steering angle and acceleration of the last valid driving command it
     * applied, and nothing before the first. It counts elapsed simulation time
     * without a valid driving command from the last valid one, or from run
     * start when none arrived. Once more than 200 ms of simulation time pass
     * with no valid driving command reaching it, it applies no later driving
     * command. In that case, it gives the vehicle the stop response on the
     * same output until the run ends. That stop response starts no later than
     * 300 ms of simulation time after that last valid driving command or run
     * start. The check and the application share REQ-EE-006 and REQ-EE-008.
     * Phase 5 judges a driving command valid as it reaches the end of its
     * route, so both functions share one logical element. It stands apart from
     * the command carrier because it keeps working when the carriage delivers
     * nothing. By the startup identity readback decision of 2026-11-29, it
     * gives its startup identity report to the identity recorder. It gives
     * that report before the first driving command of each run is taken, and
     * gives nothing else to another logical element. Phase 8 realizes it on
     * the last element that a driving command reaches.
     */
    port eeCarriedCommandIn : EECarriedCommandInbound;
    port eeActuationOut : EEActuationOutbound;
    port eeActuationIdentityOut : EEElementIdentityReportOutbound;
  }

  /* ─── The vehicle network one level inside its boundary ─── */

  #LogicalArchitecture part def EEVehicleNetworkLogicalSystem :> EEVehicleNetworkFunctionalBoundary {
    doc /*
     * The vehicle network of phase 2, one level inside the functional
     * boundary of phase 6, with its three logical elements and the exchanges
     * between them. The boundary ports are inherited and delegated to the
     * logical elements that take or provide their items. The driving command
     * goes to the command carrier, and the applied command leaves from the
     * actuation end. Inside, carried driving commands go from the command
     * carrier to the actuation end. By the startup identity readback decision
     * of 2026-11-29, the command carrier and actuation end each send a startup
     * identity report to the identity recorder. Each sends that report before
     * the first driving command of each run is taken. Nothing runs into the
     * command carrier from another logical element, and the identity recorder
     * gives nothing to another logical element. This definition names no
     * computer, process, transport or technology.
     * eeVehicleNetworkLogicalSystem is its usage for the views, which draw
     * usages. It depicts the context's vehicleNetwork, whose definition
     * EEVehicleNetworkLogicalSystem specializes, and is bound to nothing.
     */
    part eeIdentityRecorder : EEIdentityRecorder;
    part eeCommandCarrier : EECommandCarrier;
    part eeActuationEnd : EEActuationEnd;

    // The boundary items, delegated from the inherited ports of phase 6.
    connection eeCommandToCarrierDelegation connect drivingCommandIn to eeCommandCarrier.eeCommandIn;
    connection eeActuationFromEndDelegation connect eeActuationEnd.eeActuationOut to actuationOut;

    // The exchanges between the logical elements.
    connection eeCommandExchange connect eeCommandCarrier.eeCarriedCommandOut to eeActuationEnd.eeCarriedCommandIn;
    connection eeCarrierIdentityExchange connect eeCommandCarrier.eeCarrierIdentityOut to eeIdentityRecorder.eeCarrierIdentityIn;
    connection eeActuationIdentityExchange connect eeActuationEnd.eeActuationIdentityOut to eeIdentityRecorder.eeActuationIdentityIn;
  }

  part eeVehicleNetworkLogicalSystem : EEVehicleNetworkLogicalSystem {
    doc /*
     * The vehicle network as the views draw it: the one usage of the logical
     * definition. It depicts the context's vehicleNetwork and is bound to
     * nothing.
     */
  }

  /* ─── Function-to-logical-element allocations (allocatedTo) ─── */

  allocation eeRecordNetworkIdentityAllocation
    allocate EEVehicleNetworkFunctionalFlow::recordNetworkIdentity to EEVehicleNetworkLogicalSystem::eeIdentityRecorder;
  allocation eeTakeDrivingCommandAllocation
    allocate EEVehicleNetworkFunctionalFlow::takeDrivingCommand to EEVehicleNetworkLogicalSystem::eeCommandCarrier;
  allocation eeCarryDrivingCommandAllocation
    allocate EEVehicleNetworkFunctionalFlow::carryDrivingCommand to EEVehicleNetworkLogicalSystem::eeCommandCarrier;
  allocation eeCheckDrivingCommandAllocation
    allocate EEVehicleNetworkFunctionalFlow::checkDrivingCommand to EEVehicleNetworkLogicalSystem::eeActuationEnd;
  allocation eeApplyDrivingCommandAllocation
    allocate EEVehicleNetworkFunctionalFlow::applyDrivingCommand to EEVehicleNetworkLogicalSystem::eeActuationEnd;

  /* ─── Views ─── */

  concern eeVehicleNetworkLogicalStructureConcern : ConceptualStructureConcern {
    doc /*
     * System architects and software developers need the logical elements of
     * the vehicle network, one level inside its functional boundary. Before
     * phase 8 allocates each logical element to a physical element, they need
     * to see which logical elements exist. They also need each element's
     * responsibility, its ports, and why each stands alone.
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
    expose eeVehicleNetworkLogicalSystem::eeCommandCarrier;
    expose eeVehicleNetworkLogicalSystem::eeActuationEnd;
    filter not (@ SysML::AllocationUsage);
    render asTreeDiagram;
  }

  concern eeVehicleNetworkFunctionMappingConcern : ConceptualFunctionMappingConcern {
    doc /*
     * System architects and verification engineers need each function of
     * phase 6 allocated to the logical element that carries it. They also
     * need each logical element to carry a function. Phase 8 allocates each
     * logical element to a physical element, and phase 10 verifies the
     * requirements that their functions carry.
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
      expose eeVehicleNetworkFunctionalFlow::takeDrivingCommand;
      expose eeVehicleNetworkFunctionalFlow::carryDrivingCommand;
      expose eeVehicleNetworkFunctionalFlow::checkDrivingCommand;
      expose eeVehicleNetworkFunctionalFlow::applyDrivingCommand;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose EEVehicleNetworkLogicalSystem::eeIdentityRecorder;
      expose EEVehicleNetworkLogicalSystem::eeCommandCarrier;
      expose EEVehicleNetworkLogicalSystem::eeActuationEnd;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_EEArchitectureLogicalArchitecture::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  concern eeVehicleNetworkInternalExchangeConcern : ConceptualInternalExchangeConcern {
    doc /*
     * Systems engineers and software developers need the exchanges of the
     * vehicle network between its logical elements, each carried item, and
     * its direction. One exchange is carried driving commands, which
     * REQ-EE-004, REQ-EE-005 and REQ-EE-007 constrain. Lack of a valid
     * driving command for more than 200 ms of simulation time starts the stop
     * response of REQ-EE-009. Another exchange is startup identity reports
     * from the command carrier and the actuation end to the identity recorder
     * for REQ-EE-010. Those reports are given before the first driving
     * command of each run is taken (the startup identity readback decision of
     * 2026-11-29). A third group is the boundary items delegated to the
     * logical element that takes or provides them. That includes the driving
     * command through the one input that REQ-EE-002 keeps. Phase 8 places the
     * exchanges on the routes.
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
