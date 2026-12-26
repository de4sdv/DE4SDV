/*
 * Refactor equivalence: baseline/pre-mbple-consolidation-2026-12,
 * packages/features/driving/. Baseline record:
 * configuration-management/baselines/bl-driving-001-p11.md.
 * This move preserves the function owners and exchanges. It adds no run or verdict.
 *
 * DE4SDV closed-loop driving logical architecture. Which
 * technology-independent logical elements carry the seven functions?
 *
 * The decomposition subject is the system of interest itself, one level below
 * the functional boundary: ClosedLoopDrivingLogicalSystem
 * specializes ClosedLoopDrivingFunctionalBoundary, so it keeps the five
 * boundary ports and adds six logical elements. The context elements stay
 * outside and undivided. The functional architecture owns the functions.
 * ClosedLoopDrivingResponsibility assigns each function to a logical element.
 * The standalone system and the vehicle use these assignments. They
 * do not establish realization, deployment or runtime results.
 *
 * Six elements, not seven (decision of 2026-11-06): functions share an
 * element when nothing requires them to be separately placeable, and split
 * where a requirement constrains the exchange between them or demands that one
 * keeps working when the other does not. Run identity and planning share the
 * planner, since the identity check is on the checkpoint the planner loads.
 * The commander and the actuation gateway are separate, since the stop
 * response of REQ-DRIVING-028 must survive the command path failing. The
 * publisher is separate, since observation is one way and off the loop.
 *
 * REQ-DRIVING-014 constrains the plan and command exchanges from planner to
 * supervisor to commander to actuation gateway. The software realization
 * assigns technology to those exchanges. Nothing here names a computer, a
 * process, a transport or a signal catalogue. Nothing here is a vehicle
 * signal specification.
 *
 * Decision of 2026-11-06 (GAP-DRIVING-005): the actuation gateway reports
 * its actuation state to the publisher. The publisher reports the cause of
 * a stop (REQ-DRIVING-029) whether the gateway applies it itself
 * (REQ-DRIVING-028) or the supervisor decides it. The publisher stays off
 * the loop. This exchange is one way, like the others to the publisher.
 */
package DE4SDV_ClosedLoopDrivingLogicalArchitecture {
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_TraceVocabulary::LogicalArchitecture;
  private import DE4SDV_ClosedLoopDrivingOperationalContext::VehicleMotionCommand;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::ClosedLoopDrivingFunctionalBoundary;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::ClosedLoopDrivingFunctionalFlow;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::closedLoopDrivingFunctionalFlow;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::CheckpointInputs;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::InputCondition;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::DrivingPlan;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::DrivingMode;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::ActuationState;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::CameraImagesInbound;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::EgoMotionInbound;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::RouteInbound;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::VehicleCommandOutbound;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::OperationalStateOutbound;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* ──────────── The ports of the exchanges inside the driving system ──────────── */

  port def CheckpointInputsOutbound {
    doc /* The output port of the checkpoint inputs of one step: the input conditioner provides them. */
    out item checkpointInputs : CheckpointInputs;
  }
  port def CheckpointInputsInbound {
    doc /* The input port of the checkpoint inputs of one step: the planner takes them. */
    in item checkpointInputs : CheckpointInputs;
  }
  port def InputConditionOutbound {
    doc /* The output port of the input condition of one step: the input conditioner reports it. */
    out item inputCondition : InputCondition;
  }
  port def InputConditionInbound {
    doc /* The input port of the input condition of one step: the loop supervisor reads it. */
    in item inputCondition : InputCondition;
  }
  port def DrivingPlanOutbound {
    doc /* The output port of a plan: the planner provides each plan, the loop supervisor passes the newest valid one on. */
    out item plan : DrivingPlan;
  }
  port def DrivingPlanInbound {
    doc /* The input port of a plan: the loop supervisor, the vehicle commander and the state publisher take plans. */
    in item plan : DrivingPlan;
  }
  port def DrivingModeOutbound {
    doc /* The output port of the mode: the loop supervisor sets it. */
    out item mode : DrivingMode;
  }
  port def DrivingModeInbound {
    doc /* The input port of the mode: the vehicle commander and the state publisher follow it. */
    in item mode : DrivingMode;
  }
  port def MotionCommandOutbound {
    doc /* The output port of a command inside the driving system: the vehicle commander issues it. */
    out item command : VehicleMotionCommand;
  }
  port def MotionCommandInbound {
    doc /* The input port of a command inside the driving system: the actuation gateway takes it. */
    in item command : VehicleMotionCommand;
  }
  port def ActuationStateOutbound {
    doc /* The output port of the actuation state inside the driving system: the actuation gateway reports it. */
    out item actuationState : ActuationState;
  }
  port def ActuationStateInbound {
    doc /* The input port of the actuation state inside the driving system: the publisher takes it. */
    in item actuationState : ActuationState;
  }

  /* ──────────────── The six logical elements of the driving system ──────────────── */

  part def InputConditioner {
    doc /*
     * Carries the assembly of the checkpoint inputs. It takes the camera
     * images, the ego motion, and the route at the driving system boundary.
     * For each step, it provides the checkpoint inputs and the condition of
     * those inputs. It is the ingress of the driving system; the element that
     * supplies it with the inputs stays outside.
     */
    port cameraImagesIn : CameraImagesInbound;
    port egoMotionIn : EgoMotionInbound;
    port routeIn : RouteInbound;
    port checkpointInputsOut : CheckpointInputsOutbound;
    port inputConditionOut : InputConditionOutbound;
  }

  part def TrajectoryPlanner {
    doc /*
     * Carries the identification of the run and the planning of the
     * trajectory. It holds the pinned checkpoint and refuses to plan if the
     * checkpoint differs from the one the configuration names. It records the
     * run identity and makes the plans from the checkpoint inputs. The
     * identity check is on the checkpoint this element loads, so the two
     * functions share it.
     */
    port checkpointInputsIn : CheckpointInputsInbound;
    port planOut : DrivingPlanOutbound;
  }

  part def LoopSupervisor {
    doc /*
     * Carries the supervision of the loop. It detects degraded inputs and
     * plans, and passes the newest valid plan on. It sets the mode: priming,
     * driving, or stopped with its cause. It is the one authority on the
     * mode; it issues no command of its own.
     */
    port inputConditionIn : InputConditionInbound;
    port planIn : DrivingPlanInbound;
    port validPlanOut : DrivingPlanOutbound;
    port modeOut : DrivingModeOutbound;
  }

  part def VehicleCommander {
    doc /*
     * Carries the commanding of the vehicle. It computes steering and
     * acceleration commands from the newest valid plan, the mode, and the
     * vehicle's current motion. Those commands stay within the limits of the
     * vehicle its configuration names. It computes the stop response as a
     * mode of that one command computation. It is the one command source of
     * the driving system.
     */
    port validPlanIn : DrivingPlanInbound;
    port modeIn : DrivingModeInbound;
    port egoMotionIn : EgoMotionInbound;
    port commandOut : MotionCommandOutbound;
  }

  part def ActuationGateway {
    doc /*
     * Carries the application of the commands at the actuation. It gives each
     * command to the vehicle's actuation at the driving system boundary. If
     * no valid command reaches it within the limit of REQ-DRIVING-028, it
     * applies the stop response itself. It is separate from the vehicle
     * commander so that the vehicle stops also when the command path between
     * them does not deliver. It reports its actuation state to the publisher,
     * which is off the loop. That state carries either the applied command
     * with its time or its own stop with the cause. Nothing of it flows back.
     */
    port commandIn : MotionCommandInbound;
    port vehicleCommandOut : VehicleCommandOutbound;
    port actuationStateOut : ActuationStateOutbound;
  }

  part def OperationalStatePublisher {
    doc /*
     * Carries the one-way publication of operational state for the state
     * observer outside the driving system. It publishes each plan, the motion
     * of each step, the health, and the stop with its cause. The published
     * stop covers both stops decided by the loop supervisor (the mode) and
     * stops decided by the actuation gateway (the actuation state). Nothing
     * it provides flows back into the loop, so it is separate from the
     * elements of the loop.
     */
    port planIn : DrivingPlanInbound;
    port egoMotionIn : EgoMotionInbound;
    port modeIn : DrivingModeInbound;
    port actuationStateIn : ActuationStateInbound;
    port operationalStateOut : OperationalStateOutbound;
  }

  /* ──────────────── The driving system one level inside its boundary ──────────────── */

  #LogicalArchitecture part def ClosedLoopDrivingLogicalSystem :> ClosedLoopDrivingFunctionalBoundary {
    doc /*
     * The driving system, one level inside the functional boundary.
     * It is the same system, now with its six logical elements
     * and the exchanges between them. The boundary ports are inherited and
     * delegated to the elements that take or provide their items. The ego
     * motion goes to the input conditioner, the vehicle commander, and the
     * state publisher alike. Inside, the plan goes from the planner to the
     * loop supervisor and, as the newest valid plan, on to the vehicle
     * commander. The command goes from the vehicle commander to the
     * actuation gateway. REQ-DRIVING-014 constrains these exchanges. The
     * software realization places them. No exchange runs from the state
     * publisher or the actuation gateway back into the loop.
     * This definition names no computer, process, transport or technology.
     * The local views show closedLoopDrivingLogicalSystem.
     * It represents the same system as the context's drivingSystem, not a second one.
     */
    part inputConditioner : InputConditioner;
    part planner : TrajectoryPlanner;
    part loopSupervisor : LoopSupervisor;
    part vehicleCommander : VehicleCommander;
    part actuationGateway : ActuationGateway;
    part statePublisher : OperationalStatePublisher;

    // The boundary items, delegated from the inherited ports.
    connection cameraImagesDelegation
      connect cameraImagesIn to inputConditioner.cameraImagesIn;
    connection egoMotionToConditioner
      connect egoMotionIn to inputConditioner.egoMotionIn;
    connection egoMotionToCommander
      connect egoMotionIn to vehicleCommander.egoMotionIn;
    connection egoMotionToPublisher
      connect egoMotionIn to statePublisher.egoMotionIn;
    connection routeDelegation
      connect routeIn to inputConditioner.routeIn;
    connection vehicleCommandDelegation
      connect actuationGateway.vehicleCommandOut to vehicleCommandOut;
    connection operationalStateDelegation
      connect statePublisher.operationalStateOut to operationalStateOut;

    // The exchanges between the elements, in the order of the loop.
    connection checkpointInputsExchange
      connect inputConditioner.checkpointInputsOut to planner.checkpointInputsIn;
    connection inputConditionExchange
      connect inputConditioner.inputConditionOut to loopSupervisor.inputConditionIn;
    connection planToSupervisor
      connect planner.planOut to loopSupervisor.planIn;
    connection planToPublisher
      connect planner.planOut to statePublisher.planIn;
    connection validPlanExchange
      connect loopSupervisor.validPlanOut to vehicleCommander.validPlanIn;
    connection modeToCommander
      connect loopSupervisor.modeOut to vehicleCommander.modeIn;
    connection modeToPublisher
      connect loopSupervisor.modeOut to statePublisher.modeIn;
    connection commandExchange
      connect vehicleCommander.commandOut to actuationGateway.commandIn;
    connection actuationStateToPublisher
      connect actuationGateway.actuationStateOut to statePublisher.actuationStateIn;
  }

  part closedLoopDrivingLogicalSystem : ClosedLoopDrivingLogicalSystem {
    doc /* The local views use this part to show the same system as the context's drivingSystem. */
  }

  /* ─────────────── Function-to-logical-element allocations (allocatedTo) ─────────────── */

  allocation def ClosedLoopDrivingResponsibility {
    end drivingBehavior : ClosedLoopDrivingFunctionalFlow;
    end drivingOwner : ClosedLoopDrivingLogicalSystem;

    allocation inputConditioningResponsibility
      allocate drivingBehavior.assembleInputs to drivingOwner.inputConditioner;
    allocation runIdentityResponsibility
      allocate drivingBehavior.identifyRun to drivingOwner.planner;
    allocation planningResponsibility
      allocate drivingBehavior.planTrajectory to drivingOwner.planner;
    allocation supervisionResponsibility
      allocate drivingBehavior.superviseLoop to drivingOwner.loopSupervisor;
    allocation commandingResponsibility
      allocate drivingBehavior.commandVehicle to drivingOwner.vehicleCommander;
    allocation actuationResponsibility
      allocate drivingBehavior.applyCommands to drivingOwner.actuationGateway;
    allocation publicationResponsibility
      allocate drivingBehavior.publishState to drivingOwner.statePublisher;
  }

  allocation closedLoopDrivingAssignment : ClosedLoopDrivingResponsibility
    allocate closedLoopDrivingFunctionalFlow to closedLoopDrivingLogicalSystem;

  /* ─────────────────────────────── Views ─────────────────────────────── */

  concern closedLoopDrivingLogicalStructureConcern : ConceptualStructureConcern {
    doc /*
     * System architects and software developers need the driving system's
     * logical elements, one level inside its functional boundary, to place
     * software. They need to see which elements exist, why each stands
     * alone, what responsibility each carries, and its ports.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view closedLoopDrivingLogicalStructureView {
    viewpoint selectedLogicalStructureViewpoint : SystemStructureDefinitionViewpoint {
      frame closedLoopDrivingLogicalStructureConcern;
    }
    expose closedLoopDrivingLogicalSystem;
    expose closedLoopDrivingLogicalSystem::inputConditioner;
    expose closedLoopDrivingLogicalSystem::planner;
    expose closedLoopDrivingLogicalSystem::loopSupervisor;
    expose closedLoopDrivingLogicalSystem::vehicleCommander;
    expose closedLoopDrivingLogicalSystem::actuationGateway;
    expose closedLoopDrivingLogicalSystem::statePublisher;
    filter not (@ SysML::AllocationUsage);
    render asTreeDiagram;
  }

  concern closedLoopDrivingFunctionMappingConcern : ConceptualFunctionMappingConcern {
    doc /*
     * System architects and verification engineers need each function
     * allocated to the logical element that carries it. Each element must
     * carry at least one function. This mapping guides software placement
     * and identifies which functions to exercise when checking a
     * requirement.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  view closedLoopDrivingFunctionMappingView : MVD::MatrixView {
    viewpoint selectedFunctionMappingViewpoint : SystemFunctionMappingViewpoint {
      frame closedLoopDrivingFunctionMappingConcern;
    }
    view :>> rowView {
      expose closedLoopDrivingFunctionalFlow::identifyRun;
      expose closedLoopDrivingFunctionalFlow::assembleInputs;
      expose closedLoopDrivingFunctionalFlow::planTrajectory;
      expose closedLoopDrivingFunctionalFlow::superviseLoop;
      expose closedLoopDrivingFunctionalFlow::commandVehicle;
      expose closedLoopDrivingFunctionalFlow::applyCommands;
      expose closedLoopDrivingFunctionalFlow::publishState;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose closedLoopDrivingLogicalSystem::inputConditioner;
      expose closedLoopDrivingLogicalSystem::planner;
      expose closedLoopDrivingLogicalSystem::loopSupervisor;
      expose closedLoopDrivingLogicalSystem::vehicleCommander;
      expose closedLoopDrivingLogicalSystem::actuationGateway;
      expose closedLoopDrivingLogicalSystem::statePublisher;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_ClosedLoopDrivingLogicalArchitecture::ClosedLoopDrivingResponsibility::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  concern closedLoopDrivingInternalExchangeConcern : ConceptualInternalExchangeConcern {
    doc /*
     * Systems engineers and software developers need the exchanges between
     * the driving system's logical elements, with each carried item and its
     * direction:
     * - the plan and command exchanges constrained by REQ-DRIVING-014 and
     *   REQ-DRIVING-028;
     * - the actuation state exchange timed by REQ-DRIVING-029;
     * - the boundary items delegated to the elements that take or provide
     *   them.
     * The software realization selects a technology for each exchange.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view closedLoopDrivingInternalExchangeView {
    viewpoint selectedInternalExchangeViewpoint : SystemInternalExchangeViewpoint {
      frame closedLoopDrivingInternalExchangeConcern;
    }
    expose closedLoopDrivingLogicalSystem;
    expose closedLoopDrivingLogicalSystem::**;
    filter not (@ SysML::AllocationUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    render asInterconnectionDiagram;
  }
}
