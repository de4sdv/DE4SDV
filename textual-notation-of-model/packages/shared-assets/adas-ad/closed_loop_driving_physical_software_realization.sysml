/*
 * SPDX-License-Identifier: Apache-2.0
 * Refactor equivalence: baseline/pre-mbple-consolidation-2026-12, packages/features/driving/.
 * Baseline record: configuration-management/baselines/bl-driving-001-p11.md.
 * The move preserves the INC-DRIVING-001 package body. No new run or verdict.
 * Phase 8: Which software, hardware and deployment elements realize the six Phase 7 logical elements of closed-loop driving?
 * Which technology carries the exchanges that REQ-DRIVING-014 and REQ-DRIVING-028 constrain?
 *
 * The owner's picks of 2026-11-06 (A, B, C, D, decisions 3 to 5):
 *
 * - Topology A. The loop is one Eclipse S-CORE program, a FEO agent: the
 *   fixed-execution-order framework of eclipse-score/feo runs four activities
 *   in one Linux process, in the order of the loop, once per camera frame:
 *   condition the inputs, infer the plan, supervise the loop, command the
 *   vehicle. Each activity is a software element that carries one logical
 *   element. The actuation adapter and the operational-state publisher are
 *   S-CORE applications of their own, so the stop response of REQ-DRIVING-028
 *   survives the agent, and the observation stays off the loop (phase 7).
 * - B. The planner runs the pinned AutoE2E checkpoint (source revision
 *   cb50764b8250a3c44ee5b79b87ba02c5a83b0c91) on its training framework,
 *   PyTorch, in the agent's process (amended by the owner's engine decision of
 *   2026-11-08; the pick of 2026-11-06, C++ over an ONNX export on an inference
 *   engine, is now ALT-DRIVING-ONNXENGINE-001). Whether the planner's stack
 *   stands for the checkpoint is GAP-DRIVING-003.
 * - C. Eclipse S-CORE pinned at reference_integration v0.10.0
 *   (ca2a5f03724780be3cebf3d80e0c9c0c6fa64eb2, known_good.json of
 *   2026-08-28): Communication v0.6.0 (mw::com, LoLa), Lifecycle v0.10.0
 *   (Launch Manager), Logging v0.2.6, Time v0.3.1, Configuration Management
 *   v0.3.1, Baselibs v0.2.17. Two modules sit outside that baseline: FEO at
 *   v1.0.5 (313b3d849c17881d3a11b6bf62aa2afab6565ef0) with one DE4SDV patch
 *   (GAP-DRIVING-001), and the SOME/IP gateway of INC-MW-011 at
 *   d9eac670b7534352749da3d30f52aebf5129f168, incubation code (GAP-MW-036).
 *   No source is vendored.
 * - D. KUKSA Databroker stays unselected: ALT-MW-KUKSA-001 stands. It is a
 *   QM gRPC broker of VSS signals; on the command path it would put a hop
 *   beside S-CORE communication (REQ-DRIVING-014), and on the observation
 *   path AAOS SDV consumes a typed Data Tunnel topic (decision 4). A host-side
 *   VSS broker is at most a phase 9 variation point.
 * - Decision 3. The simulator follows the wall clock and never waits for a
 *   plan (phase 0: no retiming of a slow simulation); since 2026-11-08 it
 *   runs in synchronous mode, ticked by a world-side pacer (below).
 *   Simulation time comes with each measurement (REQ-DRIVING-030) and from
 *   the world snapshot at the actuation adapter (REQ-DRIVING-028);
 *   wall-clock time from the host (REQ-DRIVING-013, -015 to -017, -019,
 *   -029, -031, -032).
 * - Decision 4. The operational state reaches AAOS SDV on the production path
 *   INC-MW-011 proved for opaque frames: the publisher's S-CORE event, the
 *   gateway's gatewayd and someipd, SOME/IP across the hypervisor into the
 *   SDV Core VM, the SOME/IP interop of SDV Core into a Data Tunnel topic,
 *   the SDV Gateway on the IVI VM, the observer application. Here the topic
 *   is typed: a VSIDL message for the driving operational state
 *   (GAP-DRIVING-006). No DE4SDV relay on the guest.
 * - Decision 5. The ego-motion sample is typed by COVESA VSS at the port where
 *   it enters the S-CORE contract (Vehicle_Speed, Vehicle_Acceleration_Longitudinal,
 *   Vehicle_Acceleration_Lateral, Vehicle_AngularVelocity_Yaw); the commanded
 *   acceleration and steering angle have no VSS signal and are two
 *   DE4SDV_VSS_Extensions candidates, local to DE4SDV (proposing them to
 *   COVESA needs the owner's word).
 *
 * Amended on the owner's decisions of 2026-11-07 to 2026-11-09, read from
 * the readiness probes P1 to P4. A probe is evidence for this amendment,
 * never a result of the increment: it closes no requirement and no case.
 *
 * - The agent's activities are Rust shells over C++ libraries (2026-11-07).
 *   FEO's topics are Rust-only at the pinned commit and its C++ binding has
 *   no topic API, so the activities that move data on FEO topics are Rust;
 *   the simulator client, the mw::com skeletons and the conversions are C++
 *   libraries behind them.
 * - FEO runs one chain per camera frame through an event trigger, a DE4SDV
 *   patch on top of v1.0.5 (owner decision (a) of 2026-11-07): the
 *   scheduler waits for the next frame instead of a timer, takes the newest
 *   frame and counts the frames it skipped. Unpatched FEO is timer-paced
 *   only. upstream.md says what DE4SDV has put to the FEO maintainers.
 * - FEO builds beside the v0.10.0 modules only with eight
 *   single_version_override entries that force the reference integration's
 *   pins: Communication 0.6.0, Lifecycle 0.10.0, Baselibs 0.2.17,
 *   score_crates 0.0.11, score_docs_as_code 8.6.0, score_bazel_platforms
 *   1.1.0, score_tooling 3.0.1 and flatbuffers 25.12.19.bcr.1. The set is
 *   DE4SDV's integration metadata, checked again whenever FEO or the
 *   baseline moves (GAP-DRIVING-001).
 * - The Launch Manager runs as root: it changes the user of each program it
 *   starts (setuid, setgroups), which an unprivileged Launch Manager cannot.
 * - Engine (2026-11-08): the planner runs PyTorch in the agent's process. Four
 *   exports of the checkpoint to ONNX exhausted 64 GB of host memory in the
 *   exporter's graph passes without reporting an unsupported operator, so
 *   TensorRT and ONNX Runtime have no model to run. The planning stack is the
 *   checkpoint with DE4SDV's rounding-level kernel changes (the owner's stack
 *   decision of 2026-11-08), pinned with its libraries (the library pin of
 *   2026-11-08): torch 2.7.1 built for CUDA 12.8, triton 3.3.1 and the cuDNN of
 *   nvidia-cudnn-cu12 9.26.0.51, with no TensorRT, ONNX Runtime or CUDA 13
 *   library in the planner's environment.
 * - Clock (2026-11-08, amending decision 3): the simulator runs in synchronous
 *   mode with a fixed 100 ms step, and a world-side pacer of the bench's
 *   scenario tooling ticks it on the wall clock, so the simulation keeps
 *   wall-clock pace (real-time factor 0.99999 in the probe) while no client of
 *   the loop ticks it. The simulator's own asynchronous modes ran ahead of the
 *   wall clock or captured off the 100 ms grid. Capture times come from the
 *   frame index: the simulator stores the step as a 32-bit float, and its
 *   stamps drift off the grid that the checkpoint's history cache matches
 *   exactly.
 * - Recording (2026-11-09): separate real-time recordings per host, each
 *   showing its clocks: the simulator's chase view rendered and encoded by
 *   the simulator host's NVENC encoder after one warm-up lap, the IVI VM's
 *   display recorded on the guest, and the terminal sessions recorded as
 *   terminal sessions; nothing retimed. It supersedes the single capture of
 *   2026-11-06 (phase 10).
 * - Bench rules (2026-11-09), the bench's eight operating rules: pinned code
 *   for the planner; a parity check at start; capture-safe preprocessing in
 *   the planner; no recompilation after the warm-up; the history cache at 64
 *   entries for the five interleaved history streams of a 10 Hz loop;
 *   capture times from the frame index; the simulator never on the
 *   planner's card; one warm-up lap of the route with every camera, the
 *   recording view included, in the same simulator session before any
 *   judged or recorded run.
 * - The bench is three hosts (2026-11-09): the S-CORE host with the
 *   planner's GPU, the simulator host with its own GPU, and the guest host
 *   with KVM for the two AAOS SDV guests. The simulator's exchanges cross
 *   the bench network between the simulator host and the S-CORE host; the
 *   operational state crosses a VXLAN segment from the S-CORE host into the
 *   guests' bridge. The cloud's GPU hosts nest no VM, and the planner missed
 *   its 100 ms budget whenever the simulator rendered on its card.
 * - With the simulator on its own card the planner met REQ-DRIVING-013's
 *   budget in the probe at wall-clock pace, so the increment needed no
 *   redirect then: the charter's hold/redirect condition was not met in the
 *   probe. The first verification runs later missed the budget narrowly,
 *   and the owner accepted the miss; later runs kept it with almost no
 *   margin (GAP-DRIVING-013).
 * - GAP-DRIVING-002 and GAP-DRIVING-004 are retired. The gateway built at
 *   the v0.10.0 modules, its mw::com side received every sample of a 0.6.0
 *   publisher, and SOME/IP between two hosts completed the subscription and
 *   carried 600 of 600 events to the IVI VM in order. The simulator's
 *   client library linked into an S-CORE application with one C++ standard
 *   library, read a camera frame and applied a vehicle control.
 *
 * Amended on the owner's decision of 2026-11-12, after phase 10, from the
 * bench that implements this realization. Each mapping record now names
 * where the bench keeps the contract that phase 10 authored and says what
 * is left to do; every record stays a candidate.
 *
 * - The command law is pure pursuit of the plan's path
 *   (MAP-DRIVING-COMMAND). The law this file stated before, the plan's
 *   curvature at the control horizon turned into a front-wheel angle, was
 *   run first: in its two runs of the closed-loop scenario (2026-11-09)
 *   every steering command of the first 23 s was 4 to 10 degrees to the
 *   right, and pure pursuit of the same plans asks for less than 1 degree
 *   in more than nine of ten.
 * - A plan carries the path that its 64 pairs give, beside the pairs
 *   (MAP-DRIVING-PLAN); the command law steers on it.
 * - The loop supervision does not stop on a missed planning period
 *   (MAP-DRIVING-MODE). No requirement asks for that stop; a late plan
 *   stops the vehicle when it is stale (REQ-DRIVING-026).
 * - The operational state has three Data Tunnel topics of one message
 *   type, one per event (MAP-DRIVING-OPERATIONAL-STATE).
 * - The route provider announces the route to the agent again and again,
 *   so that a route can grow old (MAP-DRIVING-ROUTE).
 * - The vehicle's longitudinal response is not identified yet: the table
 *   of the shipped vehicle configuration is a placeholder
 *   (MAP-DRIVING-VEHICLE-CONTROL).
 *
 * Alternatives recorded and not selected:
 * - ALT-DRIVING-PLAINAPPS-001: four plain S-CORE applications instead of the
 *   FEO agent, every exchange of the loop over mw::com. Cheaper to build, no
 *   fixed-order scheduler, two more process hops inside the 100 ms budget of
 *   REQ-DRIVING-013. The fallback if GAP-DRIVING-001 closes against FEO.
 * - ALT-DRIVING-SIMBRIDGE-001: a separate simulation-bridge process holding
 *   the simulator client and publishing camera frames over mw::com, instead
 *   of the client inside the agent's input activity. One more copy of each
 *   frame and one more hop before planning; production-like for a camera
 *   driver, not needed on the bench, where the client links into the
 *   S-CORE application.
 * - ALT-DRIVING-LIBTORCH-001: the planner in C++ on the training
 *   framework's C++ runtime over a traced or exported graph, instead of
 *   PyTorch in the agent's process. No Python on the loop and the closest
 *   numerics, but not among the runtimes the S-CORE AI Platform request
 *   names, and its graph is not exported yet. The fallback if Python in the
 *   agent's process cannot be kept (GAP-DRIVING-003).
 * - ALT-DRIVING-FEOMWCOM-001: FEO from its main branch, whose feo-com has an
 *   mw_com backend, so that the plan hops inside the agent are themselves
 *   mw::com. Unreleased, and its module file pins an older Communication;
 *   the reading question the owner closed on 2026-11-06 would not arise,
 *   the build risk grows.
 * - ALT-DRIVING-ONNXENGINE-001: the pick B of 2026-11-06, the planner in C++
 *   over an ONNX export on TensorRT, ONNX Runtime as the fallback, with no
 *   training framework on the loop. Not selected on 2026-11-08: the export did
 *   not complete (the engine decision of 2026-11-08). Open again if a change of
 *   the graph's shape lets the export fit.
 * - ALT-DRIVING-FEOGATE-001: unpatched FEO with a 1 ms cycle and the first
 *   activity blocking until the next frame. One chain per frame without a
 *   patch, but an error-level overrun log in every cycle, a cycle counter
 *   that no longer measures time, and frames queued under overload unless
 *   the activity drains to the newest. Not selected on 2026-11-07; the
 *   fallback if the patch cannot be kept.
 * - ALT-DRIVING-LOCKSTEP-001: the simulator waits for each plan before its
 *   next step. It meets the latency on one shared card, but it retimes a
 *   slow simulation against decision 3 and missed REQ-DRIVING-013's
 *   real-time factor (0.872 against 0.95 in the probe). Usable for
 *   development runs that produce no verification evidence.
 *
 * The context parts of phase 2 are realized on the bench as context parts of
 * the physical system, so the boundary connections have ends: the simulator
 * server stands for the vehicle and the road environment (System 2), the
 * scenario's route provider for the navigation (System 2, on the Linux
 * host), the AAOS SDV guests for the observing product. They stay context;
 * no logical element is allocated to them. An allocation here is a
 * responsibility assignment, no deployment, execution or runtime claim; a
 * signal mapping is no interoperability claim; a pin is no build claim. The
 * realization-readiness probe runs before phase 10 builds anything.
 */
package DE4SDV_ClosedLoopDrivingPhysicalSoftwareRealization {
  private import ScalarValues::*;
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_MethodProcess::SystemToSoftwareSignalMappingCandidate;
  private import DE4SDV_MethodProcess::LogicalToSoftwareSignalMappingRecord;
  private import DE4SDV_MethodProcess::SignalMappingDisposition;
  private import DE4SDV_TraceVocabulary::PhysicalSoftwareRealization;
  private import DE4SDV_ExecutionEnvironments::ExecutionRuntime;
  private import DE4SDV_SDVPlatformStack::LinuxPlatform;
  private import DE4SDV_SDVPlatformStack::KVMHypervisor;
  private import DE4SDV_SDVPlatformStack::EclipseSCORE;
  private import DE4SDV_SDVPlatformStack::AndroidHLOS;
  private import DE4SDV_SDVPlatformStack::AndroidSDVMiddleware;
  private import DE4SDV_SDVPlatformStack::OSHypervisorInterface;
  private import DE4SDV_AAOSSDVMiddlewareBoundary::SDVCoreBoundary;
  private import DE4SDV_AAOSSDVMiddlewareBoundary::SDVGatewayOnIVIBoundary;
  private import DE4SDV_AAOSSDVMiddlewareBoundary::DataTunnelPort;
  private import DE4SDV_ClosedLoopDrivingSystem::ClosedLoopDrivingSystem;
  private import DE4SDV_ClosedLoopDrivingSystem::gapTransportAndControl;
  private import DE4SDV_ClosedLoopDrivingSystem::gapModelInputAndFeedback;
  private import DE4SDV_ClosedLoopDrivingSystem::scoreCommandPathConcern;
  private import DE4SDV_ClosedLoopDrivingSystem::checkpointCommandAuthorityConcern;
  private import DE4SDV_ClosedLoopDrivingSystem::aaosObservationFidelityConcern;
  private import DE4SDV_ClosedLoopDrivingOperationalContext::CameraImages;
  private import DE4SDV_ClosedLoopDrivingOperationalContext::EgoMotionState;
  private import DE4SDV_ClosedLoopDrivingOperationalContext::Route;
  private import DE4SDV_ClosedLoopDrivingOperationalContext::VehicleMotionCommand;
  private import DE4SDV_ClosedLoopDrivingOperationalContext::DrivingOperationalState;
  private import DE4SDV_ClosedLoopDrivingOperationalContext::NavigationSystem;
  private import DE4SDV_ClosedLoopDrivingOperationalContext::DrivingStateObserverApplication;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::CheckpointInputs;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::InputCondition;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::DrivingPlan;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::DrivingMode;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::ActuationState;
  private import DE4SDV_ClosedLoopDrivingFunctionalArchitecture::CameraPosition;
  private import DE4SDV_VehicleSensingBoundary::MotionSensorsEERealization;
  private import DE4SDV_VehicleSensingBoundary::PerceptionSensorsEERealization;
  private import DE4SDV_ClosedLoopDrivingLogicalArchitecture::ClosedLoopDrivingLogicalSystem;
  private import DE4SDV_ClosedLoopDrivingNeedsRequirements::reqPlansAndCommandsOverSCORE;
  private import COVESA_VSS::SignalDefinitions::Vehicle_Speed;
  private import COVESA_VSS::SignalDefinitions::Vehicle_Acceleration_Longitudinal;
  private import COVESA_VSS::SignalDefinitions::Vehicle_Acceleration_Lateral;
  private import COVESA_VSS::SignalDefinitions::Vehicle_AngularVelocity_Yaw;
  private import DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_Acceleration;
  private import DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_SteeringAngle;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* ───────────── The items this phase types at the software contracts ───────────── */

  item def SimulationClock {
    doc /*
     * The simulation time of the newest world snapshot the simulator server
     * publishes, in seconds since the scenario started. A System 2 item: it
     * exists because the vehicle is simulated. REQ-DRIVING-028 counts its
     * 200 ms on this clock at the actuation adapter.
     */
    attribute simulationTime : Real;
  }

  item def EgoMotionSamplePayload :> EgoMotionState {
    doc /*
     * Typed ego-motion sample where it enters the S-CORE contract. The input
     * activity publishes it to the vehicle commander as an FEO topic. It also
     * publishes it to the state publisher as an mw::com event. COVESA VSS
     * types the four vehicle signals (decision 5). The capture time is the
     * simulation time of the measurement (REQ-DRIVING-030). The checkpoint
     * takes the history's yaw rate and curvature as zero (REQ-DRIVING-008,
     * GAP-DRIVING-010). The curvature is no vehicle signal
     * (MAP-DRIVING-EGO-MOTION).
     */
    attribute speed : Vehicle_Speed;
    attribute longitudinalAcceleration : Vehicle_Acceleration_Longitudinal;
    attribute lateralAcceleration : Vehicle_Acceleration_Lateral;
    attribute yawRate : Vehicle_AngularVelocity_Yaw;
    attribute captureTime : Real;
  }

  item def VehicleMotionCommandPayload :> VehicleMotionCommand {
    doc /*
     * The steering and acceleration command as the realization types it on
     * the mw::com event from the agent to the actuation adapter, the hop
     * REQ-DRIVING-014 constrains. The two commanded quantities have no COVESA
     * VSS signal; they are typed by two DE4SDV_VSS_Extensions candidates
     * (decision 5). The production time is wall-clock time (REQ-DRIVING-032);
     * the plan reference names the plan the command was computed from
     * (REQ-DRIVING-011, REQ-DRIVING-034).
     */
    attribute acceleration : Vehicle_ADAS_Driving_Command_Acceleration;
    attribute steeringAngle : Vehicle_ADAS_Driving_Command_SteeringAngle;
    attribute productionTime : Real;
    attribute planReference : String;
  }

  item def SimulatorVehicleControl {
    doc /*
     * Vehicle control that crosses to the simulator, and the only thing that
     * does. The actuation adapter applies it to the ego vehicle through the
     * simulator client. It sets three fields of the client library's
     * VehicleControl: throttle and brake in [0, 1], and steer in [-1, 1]. The
     * client library's API reference defines these ranges, and the release is
     * pinned in phase 10. Hand brake, reverse, manual gear shift and gear
     * stay at their defaults. The adapter converts commanded acceleration and
     * steering angle into these fields within the vehicle's limits
     * (REQ-DRIVING-012). The logical VehicleMotionCommand therefore ends at
     * the adapter, and the simulated vehicle receives this control.
     */
    attribute throttle : Real;
    attribute steer : Real;
    attribute brake : Real;
  }

  /* ───────────── Ports: one pair per item, whatever hop carries it ───────────── */

  port def CameraStreamOut {
    doc /* The camera images the simulator server streams to a client. */
    out item cameraImages : CameraImages;
  }
  port def CameraStreamIn {
    doc /* The camera images a client receives from the simulator server. */
    in item cameraImages : CameraImages;
  }
  port def EgoMotionStreamOut {
    doc /* The motion state of the ego vehicle the simulator server provides. */
    out item egoMotion : EgoMotionState;
  }
  port def EgoMotionStreamIn {
    doc /* The motion state of the ego vehicle a client reads from the simulator server. */
    in item egoMotion : EgoMotionState;
  }
  port def RouteOut {
    doc /* The route of the scenario, from the route provider. */
    out item route : Route;
  }
  port def RouteIn {
    doc /* The route of the scenario, into the input activity. */
    in item route : Route;
  }
  port def SimulationClockOut {
    doc /* The simulation time of the newest world snapshot, from the simulator server. */
    out item simulationClock : SimulationClock;
  }
  port def SimulationClockIn {
    doc /* The simulation time of the newest world snapshot, into the actuation adapter. */
    in item simulationClock : SimulationClock;
  }
  port def CheckpointInputsOut {
    doc /* The checkpoint inputs on the FEO topic from the input activity. */
    out item checkpointInputs : CheckpointInputs;
  }
  port def CheckpointInputsIn {
    doc /* The checkpoint inputs on the FEO topic into the plan inference. */
    in item checkpointInputs : CheckpointInputs;
  }
  port def InputConditionOut {
    doc /* The input condition on the FEO topic from the input activity. */
    out item inputCondition : InputCondition;
  }
  port def InputConditionIn {
    doc /* The input condition on the FEO topic into the loop supervision. */
    in item inputCondition : InputCondition;
  }
  port def DrivingPlanOut {
    doc /* A plan leaving an element: on an FEO topic inside the agent, or as an mw::com event. */
    out item plan : DrivingPlan;
  }
  port def DrivingPlanIn {
    doc /* A plan entering an element: from an FEO topic inside the agent, or from an mw::com event. */
    in item plan : DrivingPlan;
  }
  port def DrivingModeOut {
    doc /* The mode leaving the loop supervision: on an FEO topic, or as an mw::com event. */
    out item mode : DrivingMode;
  }
  port def DrivingModeIn {
    doc /* The mode entering an element: from an FEO topic, or from an mw::com event. */
    in item mode : DrivingMode;
  }
  port def EgoMotionSampleOut {
    doc /* The typed ego-motion sample leaving the input activity: an FEO topic and an mw::com event. */
    out item egoMotionSample : EgoMotionSamplePayload;
  }
  port def EgoMotionSampleIn {
    doc /* The typed ego-motion sample entering the vehicle commander or the state publisher. */
    in item egoMotionSample : EgoMotionSamplePayload;
  }
  port def MotionCommandOut {
    doc /* The typed command on the mw::com event from the vehicle commander (REQ-DRIVING-014). */
    out item command : VehicleMotionCommandPayload;
  }
  port def MotionCommandIn {
    doc /* The typed command from the mw::com event into the actuation adapter. */
    in item command : VehicleMotionCommandPayload;
  }
  port def VehicleControlOut {
    doc /* The vehicle control the actuation adapter applies at the simulated actuation. */
    out item vehicleControl : SimulatorVehicleControl;
  }
  port def VehicleControlIn {
    doc /* The vehicle control the simulator server applies to the ego vehicle. */
    in item vehicleControl : SimulatorVehicleControl;
  }
  port def OperationalStateOut {
    doc /* The operational state leaving an element on any hop of the observation path. */
    out item operationalState : DrivingOperationalState;
  }
  port def OperationalStateIn {
    doc /* The operational state entering an element on any hop of the observation path. */
    in item operationalState : DrivingOperationalState;
  }
  port def ActuationStateOut {
    doc /* The actuation adapter's actuation-state event for the publisher: the applied command with its time, or its own stop with the cause. */
    out item actuationState : ActuationState;
  }
  port def ActuationStateIn {
    doc /* The publisher's subscription to the actuation adapter's actuation state. */
    in item actuationState : ActuationState;
  }

  /* ───────────── The software elements: four activities of one agent, two applications ───────────── */

  part def InputConditioningActivity {
    doc /*
     * Carries the input conditioner of phase 7 as the first activity of the
     * FEO cycle. It is a Rust shell over a C++ library and holds the agent's
     * simulator client. The camera sensor stream and ego-vehicle motion state
     * arrive from the simulator host over the bench network on client-library
     * threads. The scenario route arrives from the route provider. Each step
     * reads the newest frame and sample and marks each with its capture time
     * in simulation time (REQ-DRIVING-030). A bench rule of 2026-11-09
     * computes capture time from the frame index at 100 ms per step, not the
     * simulator's floating-point stamp. The activity keeps the run's camera
     * and ego-motion histories (REQ-DRIVING-004, -008, -010). It gives the
     * checkpoint the history's yaw rate and curvature as zero
     * (GAP-DRIVING-010). It rasterizes the route mask and map context
     * (REQ-DRIVING-006, -007) and writes checkpoint inputs and input
     * condition to their FEO topics. It publishes the typed ego-motion sample
     * to the vehicle commander and, as an mw::com event, to the state
     * publisher. On the bench, the simulator client fills the buffer; in a
     * vehicle, a camera driver would fill the same buffer.
     */
    port cameraImagesIn : CameraStreamIn;
    port egoMotionIn : EgoMotionStreamIn;
    port routeIn : RouteIn;
    port checkpointInputsOut : CheckpointInputsOut;
    port inputConditionOut : InputConditionOut;
    port egoMotionSampleOut : EgoMotionSampleOut;
  }

  part def PlanInferenceActivity {
    doc /*
     * Carries the planner of phase 7, run identity and planning, as the second
     * activity of the FEO cycle. It is a Rust shell over a C++ library that
     * embeds the Python runtime. It runs the pinned checkpoint on PyTorch in
     * the agent's process (the engine decision of 2026-11-08). At startup, it
     * reads the configuration and computes the SHA-256 of the loaded
     * checkpoint file. If that SHA-256 differs from the configured one, or if
     * none is named, it refuses to plan (REQ-DRIVING-035). At startup, it
     * checks the pinned libraries' cuDNN version, warms up the planning stack,
     * and checks parity on a recorded input. Before the first plan, it records
     * the run identity, including the AutoE2E source revision with DE4SDV's
     * kernel changes (REQ-DRIVING-033). Each step runs the planning stack on
     * the checkpoint inputs with capture-safe preprocessing and no
     * recompilation after the warm-up. Each plan carries its producer,
     * production time, and named run record (REQ-DRIVING-031, -034). The
     * activity writes each plan to the loop supervision's FEO topic and to the
     * state publisher's mw::com event (REQ-DRIVING-015).
     */
    port checkpointInputsIn : CheckpointInputsIn;
    port planOut : DrivingPlanOut;
    port planEventOut : DrivingPlanOut;
  }

  part def LoopSupervisionActivity {
    doc /*
     * Carries the loop supervisor of phase 7 as the third activity of the FEO
     * cycle: a Rust shell over a C++ library. It judges the input condition
     * and the plan (REQ-DRIVING-023 to -027) and passes the newest valid plan
     * on. It decides the mode: driving, or the stop response with its cause.
     * A plan that misses the planning period of REQ-DRIVING-013 is no cause of
     * a stop. The mode goes to the vehicle commander on an FEO topic and to
     * the state publisher as an mw::com event (REQ-DRIVING-029). It issues no
     * command.
     */
    port inputConditionIn : InputConditionIn;
    port planIn : DrivingPlanIn;
    port validPlanOut : DrivingPlanOut;
    port modeOut : DrivingModeOut;
    port modeEventOut : DrivingModeOut;
  }

  part def VehicleCommandActivity {
    doc /*
     * Carries the vehicle commander of phase 7 as the last activity of the FEO
     * cycle: a Rust shell over a C++ library. It computes steering angle and
     * acceleration from the newest valid plan and the current motion sample
     * (REQ-DRIVING-011). It keeps both within the limits the configuration
     * names (REQ-DRIVING-012). In the stop-response mode, it commands the stop
     * response (REQ-DRIVING-020 to -022). It stamps the command with its
     * production time (REQ-DRIVING-032) and publishes it as the typed mw::com
     * event to the actuation adapter. That hop is the one REQ-DRIVING-014
     * constrains, on S-CORE communication and nothing beside it.
     */
    port validPlanIn : DrivingPlanIn;
    port modeIn : DrivingModeIn;
    port egoMotionSampleIn : EgoMotionSampleIn;
    port commandOut : MotionCommandOut;
  }

  part def DrivingAgentApplication {
    doc /*
     * The FEO agent runs as one Linux process of the fixed-execution-order
     * framework (eclipse-score/feo v1.0.5 with DE4SDV's event-trigger patch, a
     * Rust framework). It runs the four activities in loop order, once per
     * cycle. Each activity is a Rust shell over C++ libraries. FEO's topics
     * are Rust-only at the pin, and its C++ activity binding has no topic API.
     * The simulation's camera frames pace the cycle through the event trigger
     * (REQ-DRIVING-001: one plan per 100 ms step of simulation time). No two
     * consecutive steps go without a plan. The scheduler waits for the next
     * frame instead of a timer, takes the newest frame, and counts the frames
     * it skipped. A slow cycle therefore plans on a current frame, not on a
     * queued one (ASM-DRIVING-001). Inside the agent, checkpoint inputs, input
     * condition, plan, valid plan, mode, and ego-motion sample move on FEO
     * topics of the framework's communication layer. Those topics use shared
     * memory on one host and are no hops between processes. Therefore,
     * REQ-DRIVING-014 does not constrain them (owner's reading of 2026-11-06,
     * reqPlansAndCommandsOverSCOREReading). Across processes, the agent speaks
     * mw::com only. The Launch Manager of S-CORE Lifecycle starts and
     * supervises it.
     */
    port cameraImagesIn : CameraStreamIn;
    port egoMotionIn : EgoMotionStreamIn;
    port routeIn : RouteIn;
    port egoMotionSampleOut : EgoMotionSampleOut;
    port planEventOut : DrivingPlanOut;
    port modeEventOut : DrivingModeOut;
    port commandOut : MotionCommandOut;

    part conditionInputs : InputConditioningActivity;
    part inferPlan : PlanInferenceActivity;
    part superviseLoop : LoopSupervisionActivity;
    part commandVehicle : VehicleCommandActivity;

    connection cameraImagesDelegation connect cameraImagesIn to conditionInputs.cameraImagesIn;
    connection egoMotionDelegation connect egoMotionIn to conditionInputs.egoMotionIn;
    connection routeDelegation connect routeIn to conditionInputs.routeIn;
    connection egoMotionSampleDelegation connect conditionInputs.egoMotionSampleOut to egoMotionSampleOut;
    connection planEventDelegation connect inferPlan.planEventOut to planEventOut;
    connection modeEventDelegation connect superviseLoop.modeEventOut to modeEventOut;
    connection commandDelegation connect commandVehicle.commandOut to commandOut;
    connection checkpointInputsTopic connect conditionInputs.checkpointInputsOut to inferPlan.checkpointInputsIn;
    connection inputConditionTopic connect conditionInputs.inputConditionOut to superviseLoop.inputConditionIn;
    connection egoMotionSampleTopic connect conditionInputs.egoMotionSampleOut to commandVehicle.egoMotionSampleIn;
    connection planTopic connect inferPlan.planOut to superviseLoop.planIn;
    connection validPlanTopic connect superviseLoop.validPlanOut to commandVehicle.validPlanIn;
    connection modeTopic connect superviseLoop.modeOut to commandVehicle.modeIn;
  }

  part def ActuationAdapterApplication {
    doc /*
     * Carries the actuation gateway of phase 7 as a separate C++ S-CORE
     * application with a second simulator client over the bench network. It
     * subscribes to the command event and converts acceleration and steering
     * angle into simulator vehicle control (throttle, brake, steer). It keeps
     * that control within the vehicle's limits (REQ-DRIVING-012) and applies
     * it to the ego vehicle. It reads simulation time from the world snapshot.
     * If no valid command arrives for 200 ms of simulation time, it applies
     * the stop response itself (REQ-DRIVING-028). That independence is why it
     * is not an activity of the agent. It publishes its actuation state to the
     * state publisher as an mw::com event. Each event carries either the
     * applied command with its actuation time, or the adapter's own stop with
     * its cause. That path publishes the adapter's stop within the
     * REQ-DRIVING-029 limit, like the supervision's stop (amendment of
     * 2026-11-06). Nothing it knows flows back into the loop.
     */
    port commandIn : MotionCommandIn;
    port simulationClockIn : SimulationClockIn;
    port vehicleControlOut : VehicleControlOut;
    port actuationStateOut : ActuationStateOut;
  }

  part def OperationalStatePublisherApplication {
    doc /*
     * Carries the operational-state publisher of phase 7: a separate C++
     * S-CORE application off the loop. It subscribes to the agent's plan,
     * mode, and ego-motion sample events and to the actuation adapter's
     * actuation-state event. It publishes the operational state, with each
     * publication carrying its producer and time. It publishes the plan
     * (REQ-DRIVING-015), the motion sample (REQ-DRIVING-016), and health at
     * least every 200 ms even when no plan arrives (REQ-DRIVING-017). When the
     * mode changes or the actuation state reports the adapter's own stop, it
     * publishes the stop with its cause (REQ-DRIVING-029). Its one output is
     * the mw::com event that the SOME/IP gateway forwards. It has no port into
     * the agent or the adapter (REQ-DRIVING-018, -019).
     */
    port planIn : DrivingPlanIn;
    port modeIn : DrivingModeIn;
    port egoMotionSampleIn : EgoMotionSampleIn;
    port actuationStateIn : ActuationStateIn;
    port operationalStateOut : OperationalStateOut;
  }

  #PhysicalSoftwareRealization part def ClosedLoopDrivingSoftwareRealization :> ClosedLoopDrivingSystem {
    doc /*
     * The driving system as phase 8 realizes it: the same system as the
     * context's drivingSystem. It consists of the three programs on the S-CORE
     * host and the S-CORE services they use. Those services are owned here as
     * one host instance, typed by the platform stack's middleware layer. Ports
     * of the realization keep the phase 6 boundary: camera images, ego motion,
     * and route in; vehicle command and operational state out. The bench adds
     * the simulation clock as a System 2 input. Between processes, every hop
     * uses mw::com (S-CORE Communication v0.6.0). Those hops carry the command
     * to the actuation adapter (REQ-DRIVING-014) and the operational state to
     * gatewayd. They also carry the plan, mode, and ego-motion sample from the
     * agent, and the actuation state from the adapter, to the publisher. From
     * gatewayd on, the path follows INC-MW-011: gateway IPC to someipd, then
     * SOME/IP out of the host. The platform stack's application-middleware
     * adapter is the mw::com binding code of the three programs; phase 9
     * derives it per member.
     */
    port cameraImagesIn : CameraStreamIn;
    port egoMotionIn : EgoMotionStreamIn;
    port routeIn : RouteIn;
    port simulationClockIn : SimulationClockIn;
    port vehicleControlOut : VehicleControlOut;
    port operationalStateOut : OperationalStateOut;

    part drivingAgent : DrivingAgentApplication;
    part actuationAdapter : ActuationAdapterApplication;
    part statePublisherApplication : OperationalStatePublisherApplication;
    part scoreServices : EclipseSCORE {
      doc /*
       * The host's S-CORE services used by the realization, as one instance on
       * the host. Lifecycle's Launch Manager starts and supervises the three
       * programs. The SOME/IP gateway of INC-MW-011 (gatewayd and someipd at
       * d9eac670) carries the operational state out of the host.
       */
      part launchManager : ExecutionRuntime {
        doc /*
         * The Launch Manager of S-CORE Lifecycle v0.10.0 starts and supervises
         * the agent, the actuation adapter, and the publisher. It runs as root
         * because it changes each started program's user (setuid, setgroups).
         * The mw::com state a program leaves under /tmp/mw_com_lola belongs to
         * that user. If the user changes between runs, that state is cleared
         * first. Its own LmControlService needs two entries in the mw::com
         * manifest. It carries no logical element; its recovery actions are a
         * phase 10 configuration.
         */
      }
      part gatewayd {
        doc /*
         * The gatewayd process of the S-CORE SOME/IP gateway subscribes to the
         * operational-state event on mw::com and hands it to someipd over
         * gateway IPC. Together with someipd, it carries the publisher's reach
         * to the observer. It belongs to the pinned gateway, not DE4SDV code,
         * and is incubation code outside both baselines (GAP-MW-036).
         */
        port operationalStateIn : OperationalStateIn;
        port operationalStateOut : OperationalStateOut;
      }
      part someipd {
        doc /*
         * The someipd process of the S-CORE SOME/IP gateway offers the
         * operational-state service on SOME/IP. It sends each event over the
         * VXLAN segment into the guests' bridge to SDV Core's SOME/IP interop.
         * It is the last element of the driving system on the observation path.
         * It belongs to the pinned gateway, not DE4SDV code.
         */
        port operationalStateIn : OperationalStateIn;
        port operationalStateOut : OperationalStateOut;
      }
    }

    bind cameraImagesIn = drivingAgent.cameraImagesIn;
    bind egoMotionIn = drivingAgent.egoMotionIn;
    bind routeIn = drivingAgent.routeIn;
    bind simulationClockIn = actuationAdapter.simulationClockIn;
    bind vehicleControlOut = actuationAdapter.vehicleControlOut;
    bind operationalStateOut = scoreServices.someipd.operationalStateOut;
    connection commandOverSCORECommunication connect drivingAgent.commandOut to actuationAdapter.commandIn;
    connection planEventOverSCORECommunication connect drivingAgent.planEventOut to statePublisherApplication.planIn;
    connection modeEventOverSCORECommunication connect drivingAgent.modeEventOut to statePublisherApplication.modeIn;
    connection egoMotionSampleOverSCORECommunication connect drivingAgent.egoMotionSampleOut to statePublisherApplication.egoMotionSampleIn;
    connection actuationStateOverSCORECommunication connect actuationAdapter.actuationStateOut to statePublisherApplication.actuationStateIn;
    connection operationalStateOverSCORECommunication connect statePublisherApplication.operationalStateOut to scoreServices.gatewayd.operationalStateIn;
    connection operationalStateOverGatewayIPC connect scoreServices.gatewayd.operationalStateOut to scoreServices.someipd.operationalStateIn;
  }

  /* ───────────── The context realizations on the bench ───────────── */

  part def CARLASimulationServer {
    doc /*
     * The simulator server (System 2) renders the ego vehicle's cameras and
     * simulates its dynamics and road environment. On the bench, it stands for
     * the phase 2 context's vehicle and road environment. It follows the wall
     * clock and never waits for a plan (decision 3, amended on 2026-11-08). It
     * runs in synchronous mode with a fixed 100 ms step. A world-side pacer in
     * the bench's scenario tooling ticks it on the wall clock, so no element
     * of the loop ticks the world. It runs on the simulator host on its own
     * GPU. Two clients connect to it over the bench network. The agent's input
     * activity reads sensor streams. The actuation adapter sends vehicle
     * control and reads the world snapshot. Phase 10 pins its release with the
     * scenario. The loop's sensors belong to the simulator server (owner's
     * sensing decision of 2026-11-06, ASM-DRIVING-004). Its simulated sensor
     * rig renders the six camera streams and samples the ego motion placed on
     * its ports. The chase view rendered for recording is not a sensor of the
     * loop.
     */
    port cameraStreamOut : CameraStreamOut;
    port egoMotionOut : EgoMotionStreamOut;
    port simulationClockOut : SimulationClockOut;
    port vehicleControlIn : VehicleControlIn;

    part sensorRig : SimulatedSensorRig;
  }

  part def SimulatedSensorRig {
    doc /*
     * The bench's sensors (System 2): six cameras attached to the simulated
     * ego vehicle and one ego-motion source. They stand for the phase 2
     * context's vehicle cameras and motion sensors. The rig's geometry follows
     * the pinned checkpoint's dataset rig profile at source pin cb50764b
     * (Model/plugins/alpasim_driver/alpasim_autoe2e/configs/calibration/, one
     * JSON per dataset rig). That profile sets six cameras in the canonical
     * slots of Model/data_parsing/camera_slots.py. Each slot specifies native
     * image size, intrinsic matrix, and camera-to-reference pose, plus the
     * dataset's curvature rule for ego-motion history. Released checkpoints at
     * the pinned source are trained on the nuPlan and KITScenes rigs
     * (Model/plugins/alpasim_driver/README.md). The checkpoint pinned in phase
     * 10 selects the active profile, so no profile number appears here.
     * Simulated cameras use the profile's image size, field of view, and pose,
     * with their principal point at the image centre. Because the profile's
     * principal point is offset, REQ-DRIVING-005 projection operators use the
     * simulated cameras' calibration, and the offset is recorded with the pin.
     * DE4SDV_VehicleSensingBoundary types its camera as a detection camera
     * that produces object observations, so it does not type these image
     * cameras. Whether an image camera joins the sensing boundary is a
     * product-line decision, not this increment's. The rig represents the
     * two hardware groups by dependency only. It has no internal connection,
     * binding, or port because the server's ports carry the streams.
     */
    part frontCamera : SimulatedCamera { attribute :>> position = CameraPosition::front; }
    part frontLeftCamera : SimulatedCamera { attribute :>> position = CameraPosition::frontLeft; }
    part frontRightCamera : SimulatedCamera { attribute :>> position = CameraPosition::frontRight; }
    part rearLeftCamera : SimulatedCamera { attribute :>> position = CameraPosition::rearLeft; }
    part rearCamera : SimulatedCamera { attribute :>> position = CameraPosition::rear; }
    part rearRightCamera : SimulatedCamera { attribute :>> position = CameraPosition::rearRight; }
    part egoMotionSource : SimulatedEgoMotionSource;
  }

  part def SimulatedCamera {
    doc /*
     * One rendered camera of the rig at one of the six REQ-DRIVING-003
     * positions. It renders a scene image at the profile's image size, field
     * of view, and ego-vehicle pose. Each image carries the render's
     * simulation time (REQ-DRIVING-030). It is rendered, not captured: no
     * exposure, no motion blur, and no lens distortion beyond what the
     * simulator models (ASM-DRIVING-004).
     */
    attribute position : CameraPosition;
  }

  part def SimulatedEgoMotionSource {
    doc /*
     * Motion sensing: it reads the simulated ego vehicle's vehicle state, its
     * pose, velocity, acceleration and angular velocity, from the simulator's
     * physics each step. It stamps the sample with the simulation time
     * (REQ-DRIVING-030). That is ground truth: a vehicle's inertial
     * measurement unit and wheel odometry add noise, bias and latency the
     * bench does not have (ASM-DRIVING-004). The curvature the checkpoint
     * takes is derived inside the driving system (MAP-DRIVING-EGO-MOTION), not
     * here.
     */
  }

  dependency sensorRigRepresentsMotionSources from SimulatedSensorRig to MotionSensorsEERealization;
  dependency sensorRigRepresentsPerceptionSources from SimulatedSensorRig to PerceptionSensorsEERealization;

  part def ScenarioRouteProvider :> NavigationSystem {
    doc /*
     * Bench realization of the phase 2 navigation context (System 2): the
     * scenario's pinned route and destination. It reads the route from the
     * scenario configuration on the S-CORE host and hands it to the input
     * activity at run start. It runs on the S-CORE host, not on the AAOS SDV
     * guest. Therefore, AAOS SDV provides no input to the loop, and the
     * context-role decision of 2026-11-02 stays closed. The driving system
     * plans along the route and does not choose it.
     */
    port routeOut : RouteOut;
  }

  part def AAOSSDVCoreGuest {
    doc /*
     * The SDV Core VM of the AAOS SDV guest, context of the loop: Android
     * under the guest host's KVM, with the SDV Core middleware. SDV Core's
     * SOME/IP interop receives operational-state events from someipd. The Data
     * Tunnel publishes them as the typed topic that the IVI VM subscribes to
     * (decision 4). The guest owns its platform layers (owner decision of
     * 2026-10-25: the platform stack owns the guest). The SDV Core boundary
     * model of packages/architecture is referenced and bound to the middleware
     * layer. DE4SDV builds none of it.
     */
    port someIpIn : OperationalStateIn;
    port topicOut : DataTunnelPort;
    part os : AndroidHLOS;
    part sdvMiddleware : AndroidSDVMiddleware;
    ref part sdvCore : SDVCoreBoundary;
    bind sdvCore = sdvMiddleware;
    bind someIpIn = sdvCore.someIp.someIpPort;
    connection operationalStateTopicPublishedByBroker connect sdvCore.someIp.topicPublishOut to sdvCore.dataTunnel.topicPublishPort;
    bind topicOut = sdvCore.dataTunnel.topicSubscribePort;
  }

  part def AAOSIVIGuest {
    doc /*
     * The IVI VM of the AAOS SDV guest, context of the loop: Android under the
     * guest host's KVM, with the SDV Gateway and observer application. That
     * phase 2 observer application presents the plan, vehicle state, and
     * health to the driver. It subscribes to the typed topic through the SDV
     * Gateway and sends nothing to the driving system. The observer
     * application is a bench build item, named here, not claimed.
     */
    port topicIn : DataTunnelPort;
    part os : AndroidHLOS;
    part sdvGateway : SDVGatewayOnIVIBoundary;
    part stateObserver : DrivingStateObserverApplication {
      doc /*
       * The observer application of the bench, a build item named here, not
       * claimed. It presents the operational state and nothing else (owner
       * decision 2026-11-06). It shows the plan with its producer, production
       * time, and the run record it names. It also shows the vehicle state
       * sample with its sample time, health, mode with the cause of a stop,
       * and the run identity. No camera images, no commands, no route; nothing
       * back. Its screen shows two clocks side by side: the simulation time of
       * the newest input and the wall-clock time of the publication. That
       * layout prevents mixing time domains. The screen's recording is phase
       * 10 evidence.
       */
      port operationalStateIn : OperationalStateIn;
    }
    bind topicIn = sdvGateway.dataTunnelPort;
    connection operationalStateThroughSDVGateway connect sdvGateway.clientPort to stateObserver.operationalStateIn;
  }

  part def ClosedLoopDrivingLinuxHost {
    doc /*
     * The S-CORE host of the bench (owner decision of 2026-11-09: three
     * hosts). It runs x86_64 Linux with the planner's GPU, an NVIDIA RTX PRO
     * 6000 class card that runs nothing else. It owns its platform layer, the
     * software realization of the driving system with its S-CORE services, and
     * the route provider. It nests no VM: the cloud's GPU hosts offer no
     * nested virtualization, so the AAOS SDV guests run on the guest host.
     * Over the bench network, camera stream, ego motion, and simulation clock
     * arrive from the simulator host, and vehicle control leaves for it. The
     * operational state leaves on SOME/IP over the VXLAN segment. A named
     * delegation connection hands each exchange to the host's own port, which
     * SysIDE draws as an edge between exposed ports. Flows between these ports
     * were not drawn in six licensed runs (42247403125 to 42253633791). Each
     * port definition carries the one item its exchange moves.
     */
    port cameraImagesIn : CameraStreamIn;
    port egoMotionIn : EgoMotionStreamIn;
    port simulationClockIn : SimulationClockIn;
    port vehicleControlOut : VehicleControlOut;
    port operationalStateOut : OperationalStateOut;
    part os : LinuxPlatform;
    part drivingSoftware : ClosedLoopDrivingSoftwareRealization;
    part routeProvider : ScenarioRouteProvider;
    connection cameraImagesDelegation connect cameraImagesIn to drivingSoftware.cameraImagesIn;
    connection egoMotionDelegation connect egoMotionIn to drivingSoftware.egoMotionIn;
    connection simulationClockDelegation connect simulationClockIn to drivingSoftware.simulationClockIn;
    connection routeFromScenario connect routeProvider.routeOut to drivingSoftware.routeIn;
    connection vehicleControlDelegation connect drivingSoftware.vehicleControlOut to vehicleControlOut;
    connection operationalStateDelegation connect drivingSoftware.operationalStateOut to operationalStateOut;
  }

  part def ClosedLoopDrivingSimulatorHost {
    doc /*
     * The simulator host of the bench (owner decision of 2026-11-09): x86_64
     * Linux with its own GPU for simulator rendering. Because of a 2026-11-09
     * bench rule, the simulator never renders on the planner's card. It owns
     * its platform layer and the simulator server. Over the bench network to
     * and from the S-CORE host, camera stream, ego motion, and simulation
     * clock leave, and vehicle control enters. That bench network is a private
     * routed link carrying the simulator's ports and nothing else. This host
     * renders the recording's chase view and encodes it with its NVENC
     * hardware encoder. Encoding follows one warm-up lap of the route in the
     * same simulator session. In the probe, a session's first lap delayed
     * camera streams once by about 300 ms at the same route point. The next
     * lap did not.
     */
    port cameraStreamOut : CameraStreamOut;
    port egoMotionOut : EgoMotionStreamOut;
    port simulationClockOut : SimulationClockOut;
    port vehicleControlIn : VehicleControlIn;
    part os : LinuxPlatform;
    part carlaServer : CARLASimulationServer;
    connection cameraStreamDelegation connect carlaServer.cameraStreamOut to cameraStreamOut;
    connection egoMotionDelegation connect carlaServer.egoMotionOut to egoMotionOut;
    connection simulationClockDelegation connect carlaServer.simulationClockOut to simulationClockOut;
    connection vehicleControlDelegation connect vehicleControlIn to carlaServer.vehicleControlIn;
  }

  part def AAOSGuestHost {
    doc /*
     * The guest host of the bench (owner decision of 2026-11-09). It runs
     * x86_64 Linux with KVM for the two AAOS SDV guests and has no loop GPU.
     * It owns its platform layer and the hypervisor; the guests run under it.
     * A VXLAN segment joins the S-CORE host to the guests' bridge, where the
     * S-CORE host takes 192.168.98.1. The SDV Core guest's INC-MW-011 SOME/IP
     * configuration expects that peer address, so the guest images stay
     * unchanged. It carries no element of the driving system and no port of
     * the loop.
     */
    part os : LinuxPlatform;
    part hypervisor : KVMHypervisor;
  }

  part def ClosedLoopDrivingPhysicalSystem {
    doc /*
     * The physical context of the bench: three hosts and the two AAOS SDV
     * guests (owner decision of 2026-11-09). The simulator's exchanges cross
     * the bench network between the simulator host and the S-CORE host. The
     * operational state crosses the VXLAN segment once on SOME/IP, from
     * someipd to the SDV Core VM. It then crosses the VMs once on the Data
     * Tunnel, from the SDV Core VM to the IVI VM. Nothing crosses back: the
     * guests are observers under the guest host's KVM. The S-CORE path view
     * draws the inside of the S-CORE host. The context exchange view draws
     * what crosses the realization's boundary on the bench and observer sides.
     */
    part linuxHost : ClosedLoopDrivingLinuxHost;
    part simulatorHost : ClosedLoopDrivingSimulatorHost;
    part guestHost : AAOSGuestHost;
    part sdvCoreGuest : AAOSSDVCoreGuest;
    part hmiGuest : AAOSIVIGuest;
    interface sdvCoreGuestUnderKVM : OSHypervisorInterface
      connect sdvCoreGuest.os.hypervisorPort to guestHost.hypervisor.guestPort;
    interface hmiGuestUnderKVM : OSHypervisorInterface
      connect hmiGuest.os.hypervisorPort to guestHost.hypervisor.guestPort;
    connection cameraStreamOverBenchNetwork connect simulatorHost.cameraStreamOut to linuxHost.cameraImagesIn {
      doc /* The six camera streams from the simulator host to the agent's input activity, over the bench network. */
    }
    connection egoMotionOverBenchNetwork connect simulatorHost.egoMotionOut to linuxHost.egoMotionIn {
      doc /* The ego vehicle's motion state from the simulator host to the agent's input activity, over the bench network. */
    }
    connection simulationClockOverBenchNetwork connect simulatorHost.simulationClockOut to linuxHost.simulationClockIn {
      doc /* The world snapshot's simulation time from the simulator host to the actuation adapter, over the bench network. */
    }
    connection vehicleControlOverBenchNetwork connect linuxHost.vehicleControlOut to simulatorHost.vehicleControlIn {
      doc /* The vehicle control from the actuation adapter to the simulator host, over the bench network, and nothing else. */
    }
    connection operationalStateOverSOMEIPAcrossVXLANSegment connect linuxHost.operationalStateOut to sdvCoreGuest.someIpIn {
      doc /* Operational state on SOME/IP from someipd to the SDV Core VM's interop. It crosses the VXLAN segment joining S-CORE host and guests' bridge (guest images unchanged). */
    }
    connection operationalStateTopicOverDataTunnelAcrossVMs connect sdvCoreGuest.topicOut to hmiGuest.topicIn {
      doc /* The operational state as the Data Tunnel topic from the SDV Core VM to the IVI VM (its VSIDL message is GAP-DRIVING-006). */
    }
  }

  part closedLoopDrivingPhysicalSystem : ClosedLoopDrivingPhysicalSystem;

  part closedLoopDrivingSoftware : ClosedLoopDrivingSoftwareRealization {
    doc /*
     * Exists for the S-CORE path view, which draws usages: the same
     * realization as the host's drivingSoftware, not a second one. Drawn
     * from the host's usage, the view also drew the host's connections to
     * the realization's ports as boxes with two ends.
     */
  }

  /* ───────────── Logical-to-physical allocations (allocatedTo) ───────────── */

  allocation inputConditionerToConditionInputs allocate ClosedLoopDrivingLogicalSystem::inputConditioner to closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::drivingAgent::conditionInputs;
  allocation plannerToInferPlan allocate ClosedLoopDrivingLogicalSystem::planner to closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::drivingAgent::inferPlan;
  allocation loopSupervisorToSuperviseLoop allocate ClosedLoopDrivingLogicalSystem::loopSupervisor to closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::drivingAgent::superviseLoop;
  allocation vehicleCommanderToCommandVehicle allocate ClosedLoopDrivingLogicalSystem::vehicleCommander to closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::drivingAgent::commandVehicle;
  allocation actuationGatewayToActuationAdapter allocate ClosedLoopDrivingLogicalSystem::actuationGateway to closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::actuationAdapter;
  allocation statePublisherToPublisherApplication allocate ClosedLoopDrivingLogicalSystem::statePublisher to closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::statePublisherApplication;
  allocation statePublisherToGatewayd allocate ClosedLoopDrivingLogicalSystem::statePublisher to closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::scoreServices::gatewayd;
  allocation statePublisherToSomeipd allocate ClosedLoopDrivingLogicalSystem::statePublisher to closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::scoreServices::someipd;

  dependency commandPublisherCarriesPlansAndCommandsOverSCORE from VehicleCommandActivity to reqPlansAndCommandsOverSCORE;

  /* ───────────── System-to-software signal mappings (the method's phase 8 exit rule) ─────────────
   * One per crossing of an information item into a software contract, each
   * with its record. A mapping is no runtime-interoperability claim. The
   * owning allocation targets the port where the item enters the contract,
   * written as a feature chain through the usage (the ports are declared on
   * the definitions, so a qualified name would resolve to the definition's
   * port, outside the realizing usage); the typed ports and the connections
   * give the other endpoints.
   */

  allocation cameraImagesIngressMapping : SystemToSoftwareSignalMappingCandidate
    allocate ClosedLoopDrivingLogicalSystem::inputConditioner
    to closedLoopDrivingPhysicalSystem.linuxHost.drivingSoftware.drivingAgent.conditionInputs.cameraImagesIn {
    item <'MAP-DRIVING-CAMERA-IMAGES'> cameraImagesIngressMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * The camera images from the simulator's camera sensors into the input
       * activity: the ingress of the loop through the simulator client. The
       * checkpoint's camera geometry and history (REQ-DRIVING-003 to -005)
       * are the receiving contract; the frames themselves are no vehicle
       * signal.
       */
      attribute :>> semanticSource = "camera images of the ego vehicle's cameras, rendered by the simulator: image frames, no vehicle signal, so no VSS typing applies; the receiving contract is the input geometry of the pinned checkpoint";
      attribute :>> softwareContractArtifact = "in: the simulator client library's camera sensor stream (sensor data callbacks on the client's threads), candidate, at the simulator release and step that section 1 of implementation/closed-loop-driving-bench/interfaces/ICD.md names; out: the checkpoint inputs on the agent's FEO topic, candidate";
      attribute :>> softwareContractMessage = "in: one image measurement per camera per sensor tick with its frame number and simulation timestamp, candidate; out: the camera history tensor of the checkpoint inputs, candidate";
      attribute :>> softwareContractField = "in: raw image buffer, width, height, field of view, timestamp, exact per the client library; out: the history slot of each camera in the checkpoint's input layout, candidate";
      attribute :>> dataTypeAndUnit = "in: 8-bit BGRA pixels per camera, simulation seconds for the timestamp; out: the checkpoint's normalized image tensor, no unit";
      attribute :>> timingQualityAndState = "one frame per camera per 100 ms of simulation time (REQ-DRIVING-001); a frame is marked with its capture time (REQ-DRIVING-030) and enters a history once (REQ-DRIVING-010); a missing or late frame sets the input condition (REQ-DRIVING-023)";
      attribute :>> transformationRule = "projection of each image into the checkpoint's camera geometry and history layout (REQ-DRIVING-003 to -005), defined by the pinned source revision; no retiming of the simulation";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bring the verification cases of REQ-DRIVING-003 to -005, -010 and -023 to evidence of record; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; system gap gapModelInputAndFeedback (camera calibration and history priming)";
    }
  }

  allocation egoMotionSampleMapping : SystemToSoftwareSignalMappingCandidate
    allocate ClosedLoopDrivingLogicalSystem::inputConditioner
    to closedLoopDrivingPhysicalSystem.linuxHost.drivingSoftware.drivingAgent.conditionInputs.egoMotionSampleOut {
    item <'MAP-DRIVING-EGO-MOTION'> egoMotionSampleMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * The ego motion from the simulator's vehicle state through the input
       * activity to the typed sample the vehicle commander and the state
       * publisher take. The owning allocation targets the typed port; its
       * item EgoMotionSamplePayload types speed, longitudinal and lateral
       * acceleration and yaw rate with COVESA VSS (decision 5). In the
       * history, the checkpoint takes yaw rate and curvature as zero
       * (GAP-DRIVING-010). It takes its speed and acceleration worked out from
       * the vehicle's poses, not from the sample (REQ-DRIVING-008).
       */
      attribute :>> semanticSource = "the motion state of the ego vehicle as the simulator reports it (its transform, velocity and acceleration vectors, angular velocity) and, out, the sample typed by COVESA VSS at the port: Vehicle_Speed [km/h], Vehicle_Acceleration_Longitudinal and _Lateral [m/s^2], Vehicle_AngularVelocity_Yaw [deg/s]";
      attribute :>> softwareContractArtifact = "in: the simulator client library's actor state of the ego vehicle, candidate; out: the agent's FEO topic for the vehicle commander and the mw::com event for the state publisher (the ego-motion sample event in section 2 of implementation/closed-loop-driving-bench/interfaces/ICD.md; payload EgoMotionSamplePayload in implementation/closed-loop-driving-bench/interfaces/include/de4sdv/driving/payloads.h), candidate";
      attribute :>> softwareContractMessage = "in: transform, velocity, acceleration and angular velocity of the ego vehicle per world snapshot, candidate; out: EgoMotionSamplePayload with its capture time, candidate";
      attribute :>> softwareContractField = "in: the transform's world matrix, velocity.x/y, acceleration.x/y, angular_velocity.z, snapshot timestamp, exact per the client library; out: speed, longitudinalAcceleration, lateralAcceleration, yawRate, captureTime, exact";
      attribute :>> dataTypeAndUnit = "in: float32 m (the transform), m/s, m/s^2, deg/s, simulation seconds; out: speed : Vehicle_Speed km/h, accelerations : Vehicle_Acceleration_* m/s^2, yawRate : Vehicle_AngularVelocity_Yaw deg/s, captureTime simulation seconds; inside the agent the checkpoint takes speed in m/s, and yaw rate and curvature as zero (GAP-DRIVING-010)";
      attribute :>> timingQualityAndState = "one sample per 100 ms step, marked with its capture time (REQ-DRIVING-030); the sample history of the run has no record twice (REQ-DRIVING-010); a missing or implausible sample sets the input condition (REQ-DRIVING-024); the publisher receives the same sample within 100 ms of wall-clock time (REQ-DRIVING-016)";
      attribute :>> transformationRule = "speed = |velocity| * 3.6 as the VSS km/h value; the checkpoint's history takes speed and acceleration worked out the source's way from the transforms, moved to the origin of the camera rig, of the 66 steps that end at the step (REQ-DRIVING-008), with yaw rate and curvature 0 (GAP-DRIVING-010), in the layout of the pinned source revision's ego-motion history";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bring the verification cases of REQ-DRIVING-008, -010, -016 and -024 to evidence of record; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; GAP-DRIVING-003 (the reference's ego-motion conventions)";
    }
  }

  allocation routeIngressMapping : SystemToSoftwareSignalMappingCandidate
    allocate ClosedLoopDrivingLogicalSystem::inputConditioner
    to closedLoopDrivingPhysicalSystem.linuxHost.drivingSoftware.drivingAgent.conditionInputs.routeIn {
    item <'MAP-DRIVING-ROUTE'> routeIngressMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * The route of the scenario from the route provider into the input
       * activity, where it becomes the route mask raster of the checkpoint
       * inputs (REQ-DRIVING-007). A route is no vehicle signal.
       */
      attribute :>> semanticSource = "the route to the scenario's destination as a sequence of map waypoints, from the scenario configuration on the host: route and map data, no vehicle signal";
      attribute :>> softwareContractArtifact = "in: the scenario's route file read by the route provider at the start of the run, and the route announcement the provider sends to the input activity (section 9 of implementation/closed-loop-driving-bench/interfaces/ICD.md), candidate; out: the route mask raster in the checkpoint inputs on the agent's FEO topic, candidate";
      attribute :>> softwareContractMessage = "in: an ordered list of waypoints in the map frame, candidate; out: the route mask and map context rasters of the checkpoint's input layout, candidate";
      attribute :>> softwareContractField = "in: waypoint x, y, heading and road id, candidate; out: the raster channels the pinned source revision defines, candidate";
      attribute :>> dataTypeAndUnit = "in: float32 metres and radians in the map frame; out: the checkpoint's raster tensors, no unit";
      attribute :>> timingQualityAndState = "read once per run before the first plan and announced to the input activity again at a fixed period of simulation time, so that a route that stops arriving grows old; the raster is recomputed per step from the ego pose; a route more than 1 s of simulation time old, a route the ego vehicle has left or a missing route sets the input condition (REQ-DRIVING-025)";
      attribute :>> transformationRule = "rasterization of the route and the map context into the ego frame of each step (REQ-DRIVING-006, -007), as the pinned source revision defines it";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bring the verification cases of REQ-DRIVING-006, -007 and -025 to evidence of record; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; system gap gapModelInputAndFeedback (coordinate frames)";
    }
  }

  allocation planMapping : SystemToSoftwareSignalMappingCandidate
    allocate ClosedLoopDrivingLogicalSystem::planner
    to closedLoopDrivingPhysicalSystem.linuxHost.drivingSoftware.drivingAgent.inferPlan.planEventOut {
    item <'MAP-DRIVING-PLAN'> planMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * The plan from the inference engine's output to the FEO topic the
       * loop supervision reads and the mw::com event the state publisher
       * takes. The owning allocation targets the event port; the FEO topic
       * is the same item one hop earlier. A plan is no vehicle signal.
       */
      attribute :>> semanticSource = "the trajectory the pinned checkpoint predicts for the next planning horizon, in the ego frame, with its producer, its production time and the run record it names: a plan, no vehicle signal";
      attribute :>> softwareContractArtifact = "in: the output tensors of the planning stack, PyTorch over the pinned checkpoint in the agent's process, candidate; out: the agent's FEO topic for the loop supervision and the mw::com plan event for the state publisher (the plan event in section 2 of implementation/closed-loop-driving-bench/interfaces/ICD.md; payload DrivingPlanPayload in implementation/closed-loop-driving-bench/interfaces/include/de4sdv/driving/payloads.h), candidate";
      attribute :>> softwareContractMessage = "in: the checkpoint's output layout (trajectory samples over the horizon), exact per the pinned source revision; out: DrivingPlan with producer, production time and run record, candidate";
      attribute :>> softwareContractField = "in: the 64 pairs of acceleration and curvature of the output head, exact per the pinned source revision; out: samples (each with its pair and the pose of the plan's path at it), horizon, producer, productionTime, runRecord, candidate";
      attribute :>> dataTypeAndUnit = "in: float32 m/s^2 and 1/m; out: the same, metres and radians for the pose of the path, and wall-clock seconds for the production time";
      attribute :>> timingQualityAndState = "one plan per 100 ms step, no two consecutive steps without one (REQ-DRIVING-001), produced within 100 ms of wall-clock time after the newest image (REQ-DRIVING-013), stamped (REQ-DRIVING-031), published for observation within 100 ms (REQ-DRIVING-015); no plan while the checkpoint identity fails (REQ-DRIVING-035)";
      attribute :>> transformationRule = "identity on the 64 pairs; each sample also carries the pose of the plan's path: the pairs integrated the way the pinned source revision integrates them, from the newest speed of the motion history of the step, in the vehicle frame of the step (x forward, y to the left); the plan names the run record (REQ-DRIVING-034); the planning stack's numerical parity with the unmodified reference is GAP-DRIVING-003";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bring the verification cases of REQ-DRIVING-001, -013, -015 and -031 to evidence of record; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; GAP-DRIVING-003, system gap gapClosedLoopPerformance (the planning times of the runs are in GAP-DRIVING-013)";
    }
  }

  allocation modeMapping : SystemToSoftwareSignalMappingCandidate
    allocate ClosedLoopDrivingLogicalSystem::loopSupervisor
    to closedLoopDrivingPhysicalSystem.linuxHost.drivingSoftware.drivingAgent.superviseLoop.modeEventOut {
    item <'MAP-DRIVING-MODE'> modeMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * The loop mode leaving loop supervision. It goes to the vehicle
       * commander on an FEO topic, beside the newest valid plan. It also goes
       * to the state publisher as an mw::com event. A mode is no vehicle
       * signal.
       */
      attribute :>> semanticSource = "the mode the loop supervision decides each step: starting, driving, or stopped with its cause (degraded camera images, motion or route, a stale or invalid plan, a refused checkpoint); a system state, no vehicle signal";
      attribute :>> softwareContractArtifact = "in: the plan and the input condition on the agent's FEO topics, candidate; out: the mode and the valid plan on FEO topics for the vehicle commander and the mw::com mode event for the state publisher (the mode event in section 2 and the causes in section 4 of implementation/closed-loop-driving-bench/interfaces/ICD.md; payload DrivingModePayload and the enumerations Mode and Cause in implementation/closed-loop-driving-bench/interfaces/include/de4sdv/driving/payloads.h), candidate";
      attribute :>> softwareContractMessage = "out: DrivingMode with the cause and the decision time, candidate";
      attribute :>> softwareContractField = "out: mode, cause, decisionTime, candidate";
      attribute :>> dataTypeAndUnit = "out: an enumeration for the mode and the cause, wall-clock seconds for the decision time; no unit";
      attribute :>> timingQualityAndState = "decided once per step; the first cause of a stop holds for the rest of the run; the stop response is published with its cause within 100 ms of wall-clock time of its start (REQ-DRIVING-029); the newest valid plan is stale when it is more than 300 ms of simulation time old at a command (REQ-DRIVING-026)";
      attribute :>> transformationRule = "state rule: starting until the first valid plan; then the input condition of REQ-DRIVING-023 to -025, a stale plan (REQ-DRIVING-026) or an invalid plan (REQ-DRIVING-027) gives the stop response with that cause, and standstill after it (REQ-DRIVING-022); a refused checkpoint gives refused from the start (REQ-DRIVING-035); otherwise driving. A plan that misses the planning period of REQ-DRIVING-013 gives no stop: the stop on a late plan is that of the stale plan. The enumerations of the contract have five modes (starting, driving, stop response, standstill, refused) and, beside none, one cause for each limit of REQ-DRIVING-023 to -028 and -035 and one for the orderly end of a run";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bring the verification cases of REQ-DRIVING-023 to -027 and -029 to evidence of record; none is started; the mode and the cause are not typed in this model yet";
      attribute :>> evidenceOrGap = "no runtime evidence of record; the actuation-side stop reaches the publisher on MAP-DRIVING-ACTUATION-STATE, not on this path";
    }
  }

  allocation commandMapping : SystemToSoftwareSignalMappingCandidate
    allocate ClosedLoopDrivingLogicalSystem::vehicleCommander
    to closedLoopDrivingPhysicalSystem.linuxHost.drivingSoftware.drivingAgent.commandVehicle.commandOut {
    item <'MAP-DRIVING-COMMAND'> commandMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * The command from the vehicle commander to the actuation adapter on
       * the mw::com event: the hop REQ-DRIVING-014 constrains between
       * processes. The owning allocation targets the typed port; its item
       * VehicleMotionCommandPayload types the acceleration and the steering
       * angle by the two DE4SDV_VSS_Extensions candidates of decision 5.
       */
      attribute :>> semanticSource = "the commanded longitudinal acceleration and front-wheel steering angle computed from the newest valid plan and the current motion (REQ-DRIVING-011), typed at the port by Vehicle_ADAS_Driving_Command_Acceleration [m/s^2] and Vehicle_ADAS_Driving_Command_SteeringAngle [degrees], DE4SDV candidates absent from the pinned VSS snapshot";
      attribute :>> softwareContractArtifact = "out: the mw::com command event from the agent to the actuation adapter (the command event in section 2 of implementation/closed-loop-driving-bench/interfaces/ICD.md; payload VehicleMotionCommandPayload in implementation/closed-loop-driving-bench/interfaces/include/de4sdv/driving/payloads.h; the vehicle configuration that names the command law in its section 5), candidate; S-CORE communication and nothing beside it (REQ-DRIVING-014)";
      attribute :>> softwareContractMessage = "out: VehicleMotionCommandPayload, one event per command, candidate";
      attribute :>> softwareContractField = "out: acceleration, steeringAngle, productionTime, planReference, exact";
      attribute :>> dataTypeAndUnit = "out: acceleration float m/s^2 (negative decelerates), steeringAngle float degrees (positive to the left, the sign of Vehicle_Chassis_SteeringWheel_Angle), productionTime wall-clock seconds, planReference string";
      attribute :>> timingQualityAndState = "one command per step from the newest valid plan (REQ-DRIVING-011), stamped (REQ-DRIVING-032); in the stop response a deceleration of 4 m/s^2 with the steering angle held until standstill (REQ-DRIVING-020 to -022); the adapter treats 200 ms of simulation time without a valid command as loss (REQ-DRIVING-028)";
      attribute :>> transformationRule = "plan to command, at the control horizon, the sample of the plan for the step of the command: the acceleration is the plan's acceleration there; the steering angle is pure pursuit of the plan's path (MAP-DRIVING-PLAN), read with the vehicle at its origin: the target is the first sample after the control horizon that lies at least the lookahead from the origin, the lookahead is 4 m plus 0.8 s times the speed of the vehicle, kept within 4 m and 15 m, and the front-wheel angle is that of the arc from the origin through the target, by the wheelbase the configuration names; both clipped to the vehicle limits it names (REQ-DRIVING-012). The law of the first design, the plan's curvature at the control horizon turned into a front-wheel angle by the wheelbase, stays selectable in the configuration and is not the shipped one: it steered to the right in every command of the two closed-loop runs made with it, where pure pursuit of the same plans asks for almost no steering. The conversion is the control part of the system gap gapModelInputAndFeedback";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bring the verification cases of REQ-DRIVING-011, -012, -014, -020 to -022 and -032 to evidence of record; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; GAP-DRIVING-001 (the agent's framework); the in-process hops before this one are not under REQ-DRIVING-014 (owner reading 2026-11-06)";
    }
  }

  allocation vehicleControlMapping : SystemToSoftwareSignalMappingCandidate
    allocate ClosedLoopDrivingLogicalSystem::actuationGateway
    to closedLoopDrivingPhysicalSystem.linuxHost.drivingSoftware.actuationAdapter.vehicleControlOut {
    item <'MAP-DRIVING-VEHICLE-CONTROL'> vehicleControlMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * The command from the actuation adapter into the simulator's vehicle
       * control: the boundary item leaves the driving system here and enters
       * the simulator client's contract. The stop response of
       * REQ-DRIVING-028 is applied on this port.
       */
      attribute :>> semanticSource = "the vehicle command applied at the simulated actuation: the simulator's VehicleControl (throttle, brake, steer), a simulator actuation contract, no vehicle signal; the commanded quantities it realizes are the two extension candidates of MAP-DRIVING-COMMAND";
      attribute :>> softwareContractArtifact = "in: the mw::com command event, candidate; out: the simulator client library's vehicle control applied to the ego vehicle, candidate, at the simulator release that section 1 of implementation/closed-loop-driving-bench/interfaces/ICD.md names, by the conversion of its section 5";
      attribute :>> softwareContractMessage = "out: VehicleControl per applied command, candidate";
      attribute :>> softwareContractField = "out: throttle, brake, steer, exact per the client library";
      attribute :>> dataTypeAndUnit = "out: throttle and brake float 0..1, steer float -1..1, no unit; in: m/s^2 and degrees";
      attribute :>> timingQualityAndState = "applied on arrival, once per command; the simulation time of the world snapshot is read with each application; after 200 ms of simulation time without a valid command the adapter applies the stop response itself (REQ-DRIVING-028) and holds it until standstill (REQ-DRIVING-022)";
      attribute :>> transformationRule = "acceleration to throttle or brake by the vehicle's longitudinal response the configuration names, steering angle to the normalized steer by its maximum steering angle, both clipped (REQ-DRIVING-012); the stop response maps 4 m/s^2 of deceleration to a brake value (REQ-DRIVING-020); the conversion is the actuation part of the system gap gapModelInputAndFeedback";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "identify the vehicle's longitudinal response on the simulator release in a calibration run: the table of the shipped vehicle configuration is a placeholder; then bring the verification cases of REQ-DRIVING-012, -020 to -022 and -028 to evidence of record; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record; the stop applied here is published through MAP-DRIVING-ACTUATION-STATE";
    }
  }

  allocation actuationStateMapping : SystemToSoftwareSignalMappingCandidate
    allocate ClosedLoopDrivingLogicalSystem::actuationGateway
    to closedLoopDrivingPhysicalSystem.linuxHost.drivingSoftware.actuationAdapter.actuationStateOut {
    item <'MAP-DRIVING-ACTUATION-STATE'> actuationStateMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * The actuation state from the actuation adapter to the state publisher
       * as an mw::com event off the loop. This 2026-11-06 amendment gives the
       * adapter's own stop (REQ-DRIVING-028) its path to REQ-DRIVING-029
       * publication. It is an actuation state, not a vehicle signal.
       */
      attribute :>> semanticSource = "the actuation state the adapter reports each step: the command it applied with its actuation time in simulation time, or that its own stop response is in force, since when and why (no valid command for 200 ms of simulation time, REQ-DRIVING-028): a system state, no vehicle signal";
      attribute :>> softwareContractArtifact = "in: the applied vehicle control and the world snapshot's simulation time inside the adapter; out: the mw::com actuation-state event for the state publisher (the actuation state event in section 2 of implementation/closed-loop-driving-bench/interfaces/ICD.md; payload ActuationStatePayload in implementation/closed-loop-driving-bench/interfaces/include/de4sdv/driving/payloads.h), candidate";
      attribute :>> softwareContractMessage = "out: ActuationState with the applied command or the stop in force, its cause and the actuation time, candidate";
      attribute :>> softwareContractField = "out: applied, acceleration, steeringAngle, actuationTime, stopInForce, stopSince, cause, candidate";
      attribute :>> dataTypeAndUnit = "out: a flag for applied, the command's m/s^2 and degrees, simulation-time seconds for the times, an enumeration for the cause; no unit";
      attribute :>> timingQualityAndState = "published once per applied command and once when the stop response begins; the publisher publishes the stop with its cause within 100 ms of wall-clock time of that event (REQ-DRIVING-029); one way, the publisher sends nothing back (REQ-DRIVING-018, -019)";
      attribute :>> transformationRule = "state rule: a valid command applied gives applied with its time; 200 ms of simulation time without a valid command gives the stop in force with the cause lost commands and the time it began (REQ-DRIVING-028); the publisher merges it with the mode of MAP-DRIVING-MODE into the one stop publication";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bring the verification cases of REQ-DRIVING-028 and -029 to evidence of record; none is started";
      attribute :>> evidenceOrGap = "no runtime evidence of record";
    }
  }

  allocation operationalStateMapping : SystemToSoftwareSignalMappingCandidate
    allocate ClosedLoopDrivingLogicalSystem::statePublisher
    to closedLoopDrivingPhysicalSystem.linuxHost.drivingSoftware.scoreServices.someipd.operationalStateOut {
    item <'MAP-DRIVING-OPERATIONAL-STATE'> operationalStateMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * The operational state along the observation path, hop by hop. It moves
       * from the publisher's mw::com event through gatewayd to someipd over
       * gateway IPC. It then crosses the VXLAN segment on SOME/IP into SDV
       * Core's SOME/IP interop. From there, a Data Tunnel topic carries it to
       * the IVI VM's SDV Gateway and the observer. One mapping covers the
       * chain's processes; the owning allocation targets someipd's port, where
       * the item leaves the host. The topic is typed (decision 4); INC-MW-011
       * proved opaque frames.
       */
      attribute :>> semanticSource = "the operational state of the driving system for observation: the plan, the motion sample and the health, each with producer and time, and the stop with its cause; a system state publication, no vehicle signal, though the motion sample inside it carries the VSS-typed fields of MAP-DRIVING-EGO-MOTION";
      attribute :>> softwareContractArtifact = "in: the mw::com operational-state event from the publisher (the operational state event in section 2 of implementation/closed-loop-driving-bench/interfaces/ICD.md), candidate; gatewayd and someipd of the SOME/IP gateway at d9eac670 with the service, instance and event ids and the message fields of its section 3, candidate; out: the SOME/IP service of the driving operational state and the Data Tunnel topics of SDV Core, typed by the message of implementation/closed-loop-driving-bench/ivi-observer/contract/de4sdv_driving_operational_state.proto through the mapping of implementation/closed-loop-driving-bench/ivi-observer/interop/de4sdv_driving_operational_state.vsidl (GAP-DRIVING-006), candidate";
      attribute :>> softwareContractMessage = "one SOME/IP service with three events, plan, vehicle state and health, mapped onto one VSIDL message DrivingOperationalState with a kind field, candidate; three Data Tunnel topics of that message type, one per event";
      attribute :>> softwareContractField = "kind, producer, time, and per kind the plan samples, the motion sample fields or the health with the mode and its cause, candidate";
      attribute :>> dataTypeAndUnit = "the plan's metres and radians, the sample's VSS units, an enumeration for the health and the cause, wall-clock seconds for the time; the SOME/IP payload is the SOME/IP serialization of the message's fields in their order, which the SOME/IP interop of SDV Core translates into the VSIDL message";
      attribute :>> timingQualityAndState = "the plan within 100 ms of its production (REQ-DRIVING-015), the motion sample within 100 ms of its receipt (REQ-DRIVING-016), the health at least every 200 ms also without a plan (REQ-DRIVING-017), the stop with its cause within 100 ms (REQ-DRIVING-029); whether the guest receives on time, late or not at all changes no plan (REQ-DRIVING-018, -019): the publisher has no port into the agent";
      attribute :>> transformationRule = "serialization to the VSIDL message at the SOME/IP interop of SDV Core; no value changes on the path; the discard and ordering behaviour of the chain is INC-MW-011's (GAP-MW-037, GAP-MW-045)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "bring the verification cases of REQ-DRIVING-015 to -019 and -029 to evidence of record; none is started; the fields of the message are not typed in this model yet";
      attribute :>> evidenceOrGap = "no runtime evidence of record; GAP-DRIVING-006 (typed topic), INC-MW-011's GAP-MW-038 (SOME/IP on the guest untested)";
    }
  }

  /* ───────────── Realization of the system interfaces ───────────── */

  comment phase8TransportSettled about gapTransportAndControl
    /*
     * Settled: S-CORE is on the functional path. The plan goes from the
     * inference to the supervision and the commander inside one FEO agent,
     * the command to the actuation adapter on an mw::com event, the
     * actuation adapter alone touches the simulator's vehicle control: no
     * planner-to-simulator bypass exists. AAOS SDV consumes the plan, the
     * vehicle state and the health as a typed Data Tunnel topic over the
     * gateway chain; the observer sends nothing back. Since phase 8: phase 10
     * authored the contract ids and the VSIDL message, and the bench keeps
     * them where MAP-DRIVING-OPERATIONAL-STATE names them; the actuation-side
     * stop reaches the publisher since the amendment of 2026-11-06
     * (MAP-DRIVING-ACTUATION-STATE); the in-process hops are settled by the
     * owner's reading (reqPlansAndCommandsOverSCOREReading).
     */

  comment reqPlansAndCommandsOverSCOREReading about reqPlansAndCommandsOverSCORE, DrivingAgentApplication
    /*
     * The owner's reading of REQ-DRIVING-014 (2026-11-06): the requirement
     * constrains the hops between processes from planning to the actuation,
     * and the one on this path is the command event from the agent to the
     * actuation adapter, mw::com. The topics inside the agent's process
     * (checkpoint inputs, input condition, plan, valid plan, mode and the
     * ego-motion sample on FEO's communication layer) are no hops between
     * processes, and REQ-DRIVING-014 does not constrain them. The placement
     * stands; the phase 10 case logs them as FEO topics. This closed the
     * phase 8 gap that asked the question; ALT-DRIVING-PLAINAPPS-001 and
     * ALT-DRIVING-FEOMWCOM-001 stay alternatives on other grounds.
     */

  comment phase8ConversionPlacement about gapModelInputAndFeedback
    /*
     * Placed, not closed: the input side of the gap (camera geometry,
     * coordinate frames, history priming, time alignment) sits in the input
     * activity (MAP-DRIVING-CAMERA-IMAGES, -EGO-MOTION, -ROUTE); the control
     * side, plan to acceleration and steering angle, in the vehicle command
     * activity (MAP-DRIVING-COMMAND); the actuation side, acceleration and
     * steering angle to throttle, brake and steer, in the actuation adapter
     * (MAP-DRIVING-VEHICLE-CONTROL). Phase 10 built the conversions in these
     * places and ran them in the closed loop; gapModelInputAndFeedback says
     * at the baseline decision what the runs found.
     */

  /* ───────────── Assumptions and gaps of the realization ───────────── */

  item <'ASM-DRIVING-001'> asmFixedOrderCycleCarriesTheLoop : IncrementAssumption {
    doc /*
     * The fixed-execution-order cycle of FEO v1.0.5 with DE4SDV's event
     * trigger can host the loop. Four activities with startup, step, and
     * shutdown run in loop order once per camera frame at 10 Hz simulation
     * time. Each activity is a Rust shell over C++ libraries. The trigger
     * takes the newest frame and counts skipped frames. The inference step and
     * the three other activities fit inside REQ-DRIVING-013's 100 ms
     * wall-clock budget. Readiness probes measured these parts separately. The
     * patched scheduler ran one chain per external event, and Rust and C++
     * activities built against the v0.10.0 modules. Planning took a median of
     * 90 to 91 ms per plan on its own card in the closed loop. That leaves the
     * three other activities less than 10 ms. Phase 10 ran the agent as one
     * closed-loop program. In those runs, the planning period had almost no
     * margin and was narrowly missed in some runs (GAP-DRIVING-013). No
     * evidence of record holds this, so it stays an assumption. If it fails,
     * the fallback is ALT-DRIVING-PLAINAPPS-001.
     */
  }

  item <'ASM-DRIVING-002'> asmPlannerStackStandsForTheCheckpoint : IncrementAssumption {
    doc /*
     * On the same recorded inputs, the planning stack's output equals the
     * unmodified reference's output over the pinned checkpoint within a
     * tolerance. Phase 10 fixes that tolerance against the deployed precision.
     * Thus, a stack plan counts as inference of the pinned checkpoint
     * (REQ-DRIVING-002). The run identity records the checkpoint's SHA-256 and
     * the AutoE2E source revision with DE4SDV's kernel changes
     * (REQ-DRIVING-033). The stack runs PyTorch over the checkpoint with
     * changes that alter rounding only. In the readiness probe, its fp32
     * output stayed within 9.83e-05 of the reference. Its bf16 output differed
     * from the fp32 reference by 6.49e-03 on average and 1.68e-02 at most.
     * Unmodified code's own bf16 rounding differed by 6.21e-03 on average and
     * 1.60e-02 at most. No recorded phase 10 run gave VC-DRIVING-002 a pass or
     * a fail. That case compares each plan with the reference's inference on
     * recorded inputs. Therefore, this stays an assumption backed by
     * GAP-DRIVING-003, not a result.
     */
  }

  item <'ASM-DRIVING-003'> asmSimulatorClientsInsideSCOREApplications : IncrementAssumption {
    doc /*
     * Two simulator clients coexist with the S-CORE applications on the S-CORE
     * host and reach the simulator host over the bench network. The agent's
     * input activity receives sensor streams on client-library threads and
     * reads the newest measurement in its step. Through a second connection,
     * the actuation adapter applies vehicle control and reads the world
     * snapshot. The simulator runs in synchronous mode, and only the bench's
     * world-side pacer ticks it. Neither client ticks the world, so the two
     * connections do not interfere. The readiness probe linked the client
     * library into an S-CORE application with one C++ standard library. These
     * clients belong to the bench; in a vehicle, a camera driver and actuation
     * interface would stand there.
     */
  }

  item <'ASM-DRIVING-004'> asmSimulatedSensorsStandForTheVehicles : IncrementAssumption {
    doc /*
     * The simulated sensor rig stands for the vehicle's sensors. Camera images
     * are rendered by the simulator at the rig profile's geometry, not
     * captured by a camera. Ego-motion samples come from the simulator's
     * vehicle state. They are ground truth without the noise, bias, and latency of an
     * inertial measurement unit and wheel odometry. The loop and its evidence
     * are proven on these inputs. What the proof says about a vehicle's camera
     * and motion sensors is outside this increment. This increment claims no
     * on-road behavior. If the profile's principal point differs from the
     * simulated cameras' image centre, phase 10 records the offset with the
     * pinned checkpoint. That follows the owner's sensing decision of
     * 2026-11-06. On the nuPlan profile, the readiness probe placed the six
     * cameras within 0.01 mm and 0.0001 degrees of the profile's poses. Square
     * pixels cannot reproduce the profile's unequal focal lengths at
     * 1920×1080, so each camera renders 1920×963 at the horizontal focal
     * length. Squashed to the checkpoint's 512×512 tile, the image keeps tile
     * focal lengths within 0.15 px, with principal point 9.73 px off.
     */
  }

  item <'GAP-DRIVING-001'> gapFEOOutsideReleasedBaseline : IncrementGap {
    doc /*
     * Open: FEO is not in the known_good.json of reference_integration
     * v0.10.0, the baseline the owner pinned (C). DE4SDV consumes FEO v1.0.5
     * (313b3d849c17881d3a11b6bf62aa2afab6565ef0, released 2026-02-19,
     * Apache-2.0, not vendored) with one DE4SDV patch. That patch adds the
     * event trigger from owner decision (a) of 2026-11-07, which DE4SDV keeps
     * until upstream offers the mode. FEO's module file pins its own tooling
     * versions. Beside the v0.10.0 modules, it builds only with eight
     * single_version_override entries forcing reference_integration's pins
     * (readiness probe of 2026-11-07). Its default build also applies a lint
     * aspect that fetches a toolchain from the network. Because FEO's topics
     * are Rust-only at the pin, the activities are Rust shells over C++
     * libraries. FEO's release note states that it is not released for
     * production and has no safety argumentation. Failure re-scopes to
     * ALT-DRIVING-PLAINAPPS-001; losing the patch re-scopes to
     * ALT-DRIVING-FEOGATE-001.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-DRIVING-003'> gapPlannerStackParityUnproven : IncrementGap {
    doc /*
     * Open: the planner runs the pinned checkpoint on PyTorch in the agent's
     * process (engine decision of 2026-11-08). Its ONNX export exhausted 64 GB
     * of host memory during graph passes without reporting an unsupported
     * operator. Therefore, no export exists, and none is planned for this
     * increment. Bench parity of the planning stack against the unmodified
     * reference stays open. Here the stack is the checkpoint with DE4SDV's
     * rounding-level kernel changes on the pinned libraries. Open items are
     * the tolerance against deployed precision, the recorded inputs for
     * measurement, and the stack source pin in run identity. REQ-DRIVING-035
     * refuses to plan from a checkpoint the configuration does not name.
     * Checkpoint and data terms stay open (system gap gapAdoptionAndRights).
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-DRIVING-006'> gapTypedOperationalStateTopicUnproven : IncrementGap {
    doc /*
     * Open: decision 4 takes the production path with a typed topic, a VSIDL
     * message for the driving operational state. SDV Core's Data Tunnel
     * publishes it from SOME/IP interop, and the observer consumes it through
     * the IVI VM's SDV Gateway. INC-MW-011 proved this chain for opaque frames
     * on the AEBS member, not for a typed message. The SOME/IP stack on the
     * AAOS guest is also untested there (GAP-MW-038). The bench later carried
     * the typed message in two closed-loop runs on three hosts (2026-11-10).
     * The IVI VM observer recorded 4,891 and 4,536 receipts of plan, vehicle
     * state, and health. Every field matched what the publisher sent (489,339
     * and 512,389 fields compared). What stays open: both runs ran with the
     * IVI VM's SELinux permissive on pre-merge bench branches. Moreover, no
     * evidence record binds them.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-DRIVING-007'> gapThreeHostBenchUnjoined : IncrementGap {
    doc /*
     * Open: the bench uses three hosts (owner decision of 2026-11-09). The
     * S-CORE host holds the planner's GPU, and the simulator host has its own
     * GPU. The guest host runs KVM for the two AAOS SDV guests. Cloud machines
     * are provisioned under the owner's campaign authorization, and
     * gapBoundedCloudCampaign governs the spend. Readiness probes ran them in
     * pairs. The three hosts then ran in one session with two closed-loop runs
     * (2026-11-10), each host in its own region. In that session, the VXLAN
     * segment linked the S-CORE host to the guest host across two of those
     * regions. What stays open: those runs used pre-merge bench branches, and
     * the merged bench has not run. Furthermore, the hosts are stopped and
     * exist only while the campaign keeps them. Nothing here launches compute.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item <'GAP-DRIVING-010'> gapClosedLoopHistoryFeedback : IncrementGap {
    doc /*
     * Open, and accepted as a known limit: the bounded deviation of
     * asmSourceAuthenticity (owner decision of 2026-11-09). Fed its own yaw
     * rate and curvature history in the closed loop, the pinned checkpoint
     * turns its plans away from the lane within seconds. Upstream's
     * closed-loop results at the pinned commit
     * (experiment/closed-loop/RESULTS.md) trace this to ego-motion feedback.
     * The CARLA readiness probe showed it too: the vehicle left the road or
     * route 13 to 33 s after hand-over in four runs. Therefore, the input
     * activity gives the checkpoint ego-motion history with yaw rate and
     * curvature as zero (REQ-DRIVING-008). In the readiness probe, plans then
     * no longer turned off the lane within seconds. The vehicle stayed in its
     * lane for the 12 s to the first junction, though it drifted steadily to
     * one side without steering back. At that junction, it drove straight on
     * where the route turned. The plans are therefore not what the checkpoint
     * makes on the full history it was trained with. That the route does not
     * steer the vehicle at junctions is a separate limit, independent of the
     * history (GAP-DRIVING-011). Revisit when upstream publishes a checkpoint
     * or a driver without this feedback.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }

  item <'GAP-DRIVING-011'> gapRouteChoosesNoBranch : IncrementGap {
    doc /*
     * Open, and accepted as a known limit (owner decision of 2026-11-10): the
     * pinned checkpoint takes no turn from the route. Compare a hard-left
     * route and its hard-right mirror under the same camera images, map, and
     * motion history. That swap changes planned heading at 6.4 s by at most
     * 0.02 degrees, where a junction turn needs about 60. This holds with
     * REQ-DRIVING-008 motion history (yaw rate and curvature zero) and with
     * the recorded history. It also holds with a road-wide route corridor as
     * in training data, and with a destination marker 40 m along the route.
     * With cameras blanked and no map, the route is the only navigation input,
     * giving 0.01 degrees. Upstream's other released checkpoint
     * (kitscenes-epoch-5) moves its planned heading by at most 1.5 degrees for
     * the corridor. For a route that ends 40 m ahead in a destination marker,
     * it moves planned heading by 4 degrees. Upstream's route-reconstruction
     * head reads the navigation encoder's route contribution, not the fused
     * camera and navigation features the planner sees
     * (Model/model_components/reactive_e2e.py). Its training therefore teaches
     * encoding the route, not driving along it. Upstream's evaluation
     * (Academic_Paper/AutoE2E_Route_Conditioned/paper_en.md) states that its
     * route-reconstruction score is not evidence that the policy drove along
     * the route. It lists route-determined branch choice as a hypothesis still
     * to be tested. So the route enters the plans but does not choose the
     * branch at a junction. The scenario's route therefore needs no branch
     * choice. Every junction on it is passed straight on (CARLA's route
     * planner gives only lane-follow and straight road options). The evidence
     * claims no route following at junctions. Revisit when upstream publishes
     * a checkpoint whose plans take the turn from the route.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }

  item <'GAP-DRIVING-012'> gapPlansKeepNoLane : IncrementGap {
    doc /*
     * Open, and accepted as a known limit (owner decision of 2026-11-10):
     * the pinned checkpoint does not keep the vehicle in its lane. Two bench
     * errors made the first straight-route closed-loop runs (2026-11-10) drift
     * left faster than the plans asked. Both errors were corrected that day.
     * First, the actuation adapter applied every steering command at twice its
     * angle. It scaled steer by the 35 degree command limit instead of the
     * vehicle's 70 degree maximum steering angle (MAP-DRIVING-VEHICLE-CONTROL).
     * Second, the command law treated a later plan sample's pose, including
     * heading, as the vehicle's pose. At the median of two runs, it asked for
     * 0.6 degrees more left steering than the plan did. Three runs followed
     * both corrections, using REQ-DRIVING-008 motion history. In those runs,
     * the vehicle stayed within 0.16 m of the route for the first 10 s after
     * the first plan. From 15 s to 30 s, its heading turned 2.3 to 2.4 degrees
     * to the right in each run. In two runs, the vehicle crossed the right
     * lane marking 31.5 s and 35.1 s after the first plan. In the third run,
     * it was 1.4 m left of the route after 30 s. Between 10 s and 14 s, its
     * heading turned 1.6 degrees left on a 0.01 degree mean steering command.
     * What turned the simulated vehicle is not determined. The plans steered
     * back on neither side. Of 269 plans made with the vehicle over 0.3 m
     * right of the route, none pointed back toward it. Of 165 plans made over
     * 0.3 m left, 25 pointed back, by at most 0.5 degrees. Plans begin with a
     * right turn, 0.6 degrees of heading after 0.1 s, also when held on and
     * aligned with the route. The checkpoint's output for upstream's own
     * recorded sample begins the same way. With yaw history also zero, the
     * readiness probe showed the same: the vehicle drifted steadily to one
     * side without steering back (GAP-DRIVING-010). Other bench-side causes
     * were checked. Bench inputs to the checkpoint were read against
     * upstream's code and, in one run, written out and viewed. Camera order,
     * image orientation, colour order, motion history, and map and route
     * rasters match the form upstream's code takes. The motion history carries
     * only speed and acceleration (REQ-DRIVING-008), and the camera's
     * principal point is 0.08 degrees off centre. With its own yaw history,
     * the checkpoint turns its plans off the lane within seconds
     * (GAP-DRIVING-010). Without that history, as here, the plans do not
     * correct a drift. So neither setting keeps the vehicle in its lane. The
     * evidence therefore claims no lane keeping and no driving along the
     * route, and the review of NEED-DRIVING-001 (SC-DRIVING-005) names this
     * limit. Revisit when upstream publishes a checkpoint that keeps its lane
     * in a closed loop.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }

  item <'GAP-DRIVING-013'> gapPlanningPeriodNarrowlyMissed : IncrementGap {
    doc /*
     * Open, and accepted as a known limit (owner decision of 2026-11-10):
     * the planning period of REQ-DRIVING-013 is kept with almost no margin.
     * That period was narrowly missed in the runs behind that decision. Three
     * straight-route closed-loop runs (2026-11-10) produced 595, 585, and 588
     * of 600 plans in time (99.2 %, 97.5 %, and 98.0 %). In those 60 s
     * windows, in-time means within 100 ms after the newest camera image was
     * available. In each run, two consecutive plans missed the limit, and the
     * latest plan was 1.7, 7.7, and 3.1 ms late. Since then, the agent draws
     * each step's navigation raster when the step's world snapshot arrives,
     * ahead of the step. Two complete closed-loop runs with that change met
     * the criterion: all 600 plans of the window were in time. Their latest
     * plans were produced 96.5 and 98.3 ms after their newest image. Two later
     * runs
     * ended in a stop response before completing the window and cannot show
     * the criterion. In one, all 504 plans were in time, the latest after 99.1
     * ms. In the other, three plans were late before the stop response began.
     * In an earlier run (2026-11-09), the vehicle stood after a contact for
     * about three quarters of the window. There, 594 of 600 plans were in time
     * (99.0 %) and no two consecutive plans missed, meeting the criterion at
     * its limit. The margin is small by construction: checkpoint inference
     * alone takes about 90 ms. A delay of a few milliseconds anywhere in the
     * step therefore causes a miss. In another run, the agent only planned
     * alongside and wrote checkpoint inputs to disk every 50th frame. That run
     * was in time on 585 of its 600 plans. The limit stays at 100 ms, the
     * planning period. The accepted miss does not change that limit. The
     * original hold or redirect condition is in gapClosedLoopPerformance
     * at baseline/pre-mbple-consolidation-2026-12. Revisit with a faster
     * host, or with a faster engine for the checkpoint, which changes its
     * numbers and needs its own parity evidence.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }


  /* ───────────── Concerns and views of the phase ───────────── */

  concern closedLoopDrivingPhysicalStructureConcern : PhysicalStructureConcern {
    doc /*
     * System architects and software developers need the nested software and
     * platform elements that realize the driving system on the bench. This
     * includes the three hosts with their platform layers, the S-CORE
     * services, the three programs, and the agent's four activities. It also
     * includes the route provider, the simulator with its rig, the hypervisor,
     * and the two AAOS SDV guests.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view closedLoopDrivingPhysicalStructureView {
    viewpoint selectedPhysicalStructureViewpoint : PhysicalStructureDefinitionViewpoint {
      frame closedLoopDrivingPhysicalStructureConcern;
    }
    expose closedLoopDrivingPhysicalSystem;
    expose closedLoopDrivingPhysicalSystem::linuxHost;
    expose closedLoopDrivingPhysicalSystem::linuxHost::os;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::drivingAgent;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::drivingAgent::conditionInputs;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::drivingAgent::inferPlan;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::drivingAgent::superviseLoop;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::drivingAgent::commandVehicle;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::actuationAdapter;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::statePublisherApplication;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::scoreServices;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::scoreServices::launchManager;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::scoreServices::gatewayd;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::scoreServices::someipd;
    expose closedLoopDrivingPhysicalSystem::linuxHost::routeProvider;
    expose closedLoopDrivingPhysicalSystem::simulatorHost;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::os;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::carlaServer;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::carlaServer::sensorRig;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::carlaServer::sensorRig::frontCamera;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::carlaServer::sensorRig::frontLeftCamera;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::carlaServer::sensorRig::frontRightCamera;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::carlaServer::sensorRig::rearLeftCamera;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::carlaServer::sensorRig::rearCamera;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::carlaServer::sensorRig::rearRightCamera;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::carlaServer::sensorRig::egoMotionSource;
    expose closedLoopDrivingPhysicalSystem::guestHost;
    expose closedLoopDrivingPhysicalSystem::guestHost::os;
    expose closedLoopDrivingPhysicalSystem::guestHost::hypervisor;
    expose closedLoopDrivingPhysicalSystem::sdvCoreGuest;
    expose closedLoopDrivingPhysicalSystem::sdvCoreGuest::os;
    expose closedLoopDrivingPhysicalSystem::sdvCoreGuest::sdvMiddleware;
    expose closedLoopDrivingPhysicalSystem::sdvCoreGuest::sdvCore;
    expose closedLoopDrivingPhysicalSystem::hmiGuest;
    expose closedLoopDrivingPhysicalSystem::hmiGuest::os;
    expose closedLoopDrivingPhysicalSystem::hmiGuest::sdvGateway;
    expose closedLoopDrivingPhysicalSystem::hmiGuest::stateObserver;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    render asTreeDiagram;
  }

  concern closedLoopDrivingPhysicalAllocationConcern : PhysicalLogicalMappingConcern {
    doc /*
     * System architects, verification engineers, and open-source reviewers
     * need each phase 7 logical element allocated to its carrying software
     * element, with each carrying one. Those elements are the agent's four
     * activities, the actuation adapter, the publisher, and the two gateway
     * processes linking publisher to observer. An allocation is a
     * responsibility assignment, not a deployment or runtime claim.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view closedLoopDrivingPhysicalLogicalMappingView : MVD::MatrixView {
    viewpoint selectedPhysicalLogicalMappingViewpoint : PhysicalLogicalMappingViewpoint {
      frame closedLoopDrivingPhysicalAllocationConcern;
    }
    view :>> rowView {
      expose ClosedLoopDrivingLogicalSystem::inputConditioner;
      expose ClosedLoopDrivingLogicalSystem::planner;
      expose ClosedLoopDrivingLogicalSystem::loopSupervisor;
      expose ClosedLoopDrivingLogicalSystem::vehicleCommander;
      expose ClosedLoopDrivingLogicalSystem::actuationGateway;
      expose ClosedLoopDrivingLogicalSystem::statePublisher;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::drivingAgent::conditionInputs;
      expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::drivingAgent::inferPlan;
      expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::drivingAgent::superviseLoop;
      expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::drivingAgent::commandVehicle;
      expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::actuationAdapter;
      expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::statePublisherApplication;
      expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::scoreServices::gatewayd;
      expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::scoreServices::someipd;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_ClosedLoopDrivingPhysicalSoftwareRealization::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  view closedLoopDrivingSCOREPathExchangeView {
    doc /*
     * Shows the S-CORE path (scoreCommandPathConcern) and checkpoint plan
     * authority over commands (checkpointCommandAuthorityConcern) in one
     * software-realization interconnection. The plan enters supervision only
     * from inference, and the valid plan enters the commander only from
     * supervision. The command enters the actuation adapter only from the
     * commander, over mw::com. No other port leads to the vehicle control.
     * This exchange answers the functional-mapping question instead of a
     * matrix, because no direct function-to-software-element relation exists
     * to draw.
     */
    viewpoint selectedPhysicalInternalExchangeViewpoint : PhysicalInternalExchangeViewpoint {
      frame scoreCommandPathConcern;
      frame checkpointCommandAuthorityConcern;
    }
    expose closedLoopDrivingSoftware;
    expose closedLoopDrivingSoftware::**;
    filter not (@ SysML::AllocationUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    render asInterconnectionDiagram;
  }

  view closedLoopDrivingPhysicalContextExchangeView {
    doc /*
     * What crosses both sides of the software realization's boundary on the
     * bench, with each exchange labelled with its item. The simulator server
     * stands for the vehicle and road environment. Only the vehicle control,
     * the three fields the actuation adapter sets, enters it
     * (checkpointCommandAuthorityConcern: no other command source reaches it).
     * Out of the simulator server leave camera stream, ego motion, and
     * simulation clock; from the route provider leaves the route. The
     * simulator's exchanges cross between simulator host and S-CORE host ports
     * over the bench network. Out of the S-CORE host, the operational state
     * crosses the VXLAN segment on SOME/IP into the SDV Core VM. A topic then
     * carries it from the SDV Core VM to the IVI VM, with nothing back
     * (aaosObservationFidelityConcern). Each part, port, and exchange is
     * exposed by name. Because ports are declared on definitions, a typed
     * wildcard over a usage drew none of them (runs 42214648709, 42253633791).
     * The exchanges are connections drawn as edges between exposed ports,
     * since flows were not drawn in six runs. The insides of the realization
     * and the guests stay hidden because their port delegations are filtered
     * binds. A bind or a connection with an unexposed end draws as a box with
     * two ends (runs 42215689738, 42255511098). The path view keeps its
     * connections. The package's allocations and cross-level hypervisor
     * interfaces are filtered too.
     */
    viewpoint selectedPhysicalContextExchangeViewpoint : PhysicalContextExchangeViewpoint {
      frame aaosObservationFidelityConcern;
      frame checkpointCommandAuthorityConcern;
    }
    expose closedLoopDrivingPhysicalSystem;
    expose closedLoopDrivingPhysicalSystem::linuxHost;
    expose closedLoopDrivingPhysicalSystem::linuxHost::cameraImagesIn;
    expose closedLoopDrivingPhysicalSystem::linuxHost::egoMotionIn;
    expose closedLoopDrivingPhysicalSystem::linuxHost::simulationClockIn;
    expose closedLoopDrivingPhysicalSystem::linuxHost::vehicleControlOut;
    expose closedLoopDrivingPhysicalSystem::linuxHost::operationalStateOut;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::cameraImagesIn;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::egoMotionIn;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::routeIn;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::simulationClockIn;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::vehicleControlOut;
    expose closedLoopDrivingPhysicalSystem::linuxHost::drivingSoftware::operationalStateOut;
    expose closedLoopDrivingPhysicalSystem::linuxHost::routeProvider;
    expose closedLoopDrivingPhysicalSystem::linuxHost::routeProvider::routeOut;
    expose closedLoopDrivingPhysicalSystem::linuxHost::cameraImagesDelegation;
    expose closedLoopDrivingPhysicalSystem::linuxHost::egoMotionDelegation;
    expose closedLoopDrivingPhysicalSystem::linuxHost::simulationClockDelegation;
    expose closedLoopDrivingPhysicalSystem::linuxHost::routeFromScenario;
    expose closedLoopDrivingPhysicalSystem::linuxHost::vehicleControlDelegation;
    expose closedLoopDrivingPhysicalSystem::linuxHost::operationalStateDelegation;
    expose closedLoopDrivingPhysicalSystem::simulatorHost;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::cameraStreamOut;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::egoMotionOut;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::simulationClockOut;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::vehicleControlIn;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::carlaServer;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::carlaServer::cameraStreamOut;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::carlaServer::egoMotionOut;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::carlaServer::simulationClockOut;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::carlaServer::vehicleControlIn;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::cameraStreamDelegation;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::egoMotionDelegation;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::simulationClockDelegation;
    expose closedLoopDrivingPhysicalSystem::simulatorHost::vehicleControlDelegation;
    expose closedLoopDrivingPhysicalSystem::sdvCoreGuest;
    expose closedLoopDrivingPhysicalSystem::sdvCoreGuest::someIpIn;
    expose closedLoopDrivingPhysicalSystem::sdvCoreGuest::topicOut;
    expose closedLoopDrivingPhysicalSystem::hmiGuest;
    expose closedLoopDrivingPhysicalSystem::hmiGuest::topicIn;
    expose closedLoopDrivingPhysicalSystem::cameraStreamOverBenchNetwork;
    expose closedLoopDrivingPhysicalSystem::egoMotionOverBenchNetwork;
    expose closedLoopDrivingPhysicalSystem::simulationClockOverBenchNetwork;
    expose closedLoopDrivingPhysicalSystem::vehicleControlOverBenchNetwork;
    expose closedLoopDrivingPhysicalSystem::operationalStateOverSOMEIPAcrossVXLANSegment;
    expose closedLoopDrivingPhysicalSystem::operationalStateTopicOverDataTunnelAcrossVMs;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::InterfaceUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    attribute maxCompartmentEntries = 0;
    render asInterconnectionDiagram;
  }
}
